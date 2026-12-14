import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class VideoStudio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.skill = self.root/"installed skill"
        shutil.copytree(Path(__file__).resolve().parents[1]/"skills/video-studio", self.skill)
        self.project = self.root/"My Videos"
        self.run_tool("studio", "init", self.project)

    def run_tool(self, script, *args, ok=True):
        r = subprocess.run([sys.executable, self.skill/"scripts"/(script+".py"), *args],
                           cwd=self.root, text=True, capture_output=True)
        if not ok:
            self.assertNotEqual(r.returncode, 0)
            self.assertNotIn("Traceback", r.stderr)
            return r.stderr
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def media(self):
        folder = self.project/"Footage"
        ff = ["ffmpeg", "-v", "error", "-n", "-f", "lavfi", "-i"]
        subprocess.run(ff+["testsrc2=s=160x90:r=30:d=2", "-f", "lavfi", "-i", "sine=duration=2",
                           "-c:v","libx264","-c:a","aac",folder/"the pour.mp4"], check=True)
        subprocess.run(ff+["color=c=green:s=90x160","-frames:v","1","-threads","1",folder/"clay.png"], check=True)
        return folder

    def test_package(self):
        for path in self.skill.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if "://" not in link:
                    target = (path.parent/link.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(self.skill.resolve()) and target.is_file(), link)
        for script in ("studio", "cut", "transcribe"):
            self.assertTrue((self.skill/"scripts"/(script+".py")).is_file())

    def test_setup(self):
        self.assertIn("Passed", self.run_tool("studio", "doctor", "--test")["test"])
        prefs = self.project/"Preferences/style.md"
        prefs.write_text("keep the clay reveal")
        self.run_tool("studio", "init", self.project)
        self.assertEqual(prefs.read_text(),"keep the clay reveal")

    def test_assembly(self):
        folder = self.media()
        rows = self.run_tool("studio", "scan", folder)
        self.assertEqual(len(rows), 2)
        dest = self.project/"Exports/first edit.mp4"
        plan = self.project/"Projects/cut.json"
        clip = "../Footage/the pour.mp4"
        data = dict(size=[180,320],fps=30,audio="source",shots=[
            dict(file="../Footage/clay.png",frames=12),
            dict(file=clip,frames=15,speed=2,mute=True,fit="cover"),
            dict(file=clip,start=1,frames=30)])
        plan.write_text(json.dumps(data))
        self.assertEqual(self.run_tool("cut",plan,dest)["frames"],57)
        self.run_tool("studio","check",dest,"--frames","57","--audio","1","--size","180","320","--fps","30")
        self.run_tool("studio","check",dest,"--frames","55",ok=False)
        self.run_tool("studio","check",dest,"--audio","0",ok=False)
        self.run_tool("studio","sheet",dest,self.root/"montage.jpg")
        self.assertGreater((self.root/"montage.jpg").stat().st_size, 0)
        before = dest.read_bytes()
        self.run_tool("cut",plan,dest,ok=False)
        self.assertEqual(before,dest.read_bytes())
        data["audio"]="silent"
        plan.write_text(json.dumps(data))
        self.assertEqual(self.run_tool("cut",plan,self.root/"silent.mp4")["audio"],0)

    def test_invalid_edits(self):
        self.media()
        dest = self.root/"bad.mp4"
        plan = self.project/"test.json"
        for fields in [dict(speed=2),dict(start=4),dict(mute="yes"),dict(frames=0),dict(typo=True)]:
            shot = dict(file="Footage/the pour.mp4",frames=10)
            shot.update(fields)
            plan.write_text(json.dumps(dict(size=[160,90],fps=30,audio="source",shots=[shot])))
            self.run_tool("cut",plan,dest,ok=False)
            self.assertFalse(dest.exists())
