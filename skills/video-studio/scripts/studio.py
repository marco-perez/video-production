#!/usr/bin/env python3
"""Small local video tools for Codex. Python 3.10+, FFmpeg 5+, no pip dependencies."""
import argparse
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MEDIA = {".mov", ".mp4", ".m4v", ".webm", ".mkv", ".avi", ".mts"}
STILLS = {".jpg", ".jpeg", ".png", ".webp"}


def command(*parts):
    result = subprocess.run(list(map(str, parts)), capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode:
        raise ValueError(result.stderr[-1500:] or f"{parts[0]} failed")
    return result.stdout


def ff(*args):
    return command("ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-n", *args)


def info(path):
    path = path.resolve(strict=True)
    if not path.is_file():
        raise ValueError(f"Expected a file at {path}")
    data = json.loads(command("ffprobe", "-v", "error", "-protocol_whitelist", "file",
                              "-show_streams", "-show_format", "-of", "json", path))
    videos = [s for s in data["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")]
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    if len(videos) != 1:
        raise ValueError("Expected one picture stream. Inspect this file separately.")
    v = videos[0]
    rotation = next((s["rotation"] for s in v.get("side_data_list", []) if "rotation" in s), 0)
    return dict(size=[v["width"], v["height"]], rotation=rotation, stream=v["index"],
                seconds=float(v.get("duration") or data["format"].get("duration") or 0),
                rate=v.get("avg_frame_rate"), transfer=v.get("color_transfer"),
                audio=len(audio), channels=audio[0].get("channels") if audio else None,
                start=float(v.get("start_time", 0)),
                audio_start=float(audio[0].get("start_time", 0)) if audio else None)


def check(path, size=None, frames=None, fps=None, audio=None):
    path = path.resolve(strict=True)
    meta = info(path)
    log = ff("-progress", "pipe:1", "-i", path, "-map", f"0:{meta['stream']}",
             "-map", "0:a?", "-fps_mode", "passthrough", "-f", "null", "-")
    counts = [int(s[6:]) for s in log.splitlines() if s.startswith("frame=")]
    if not counts or not counts[-1] or "progress=end" not in log:
        raise ValueError("Incomplete video decode")
    meta["frames"] = counts[-1]
    for key, expected in (("size", size), ("frames", frames), ("audio", audio)):
        if expected is not None and meta[key] != expected:
            raise ValueError(f"{key}: expected {expected}, found {meta[key]}")
    if fps is not None:
        from fractions import Fraction
        if Fraction(meta["rate"]) != Fraction(fps):
            raise ValueError(f"Expected average rate {fps}, found {meta['rate']}")
        if frames and abs(meta["seconds"] - frames / float(Fraction(fps))) > 1 / float(Fraction(fps)):
            raise ValueError("Video duration differs from the plan")
    return dict(meta, decoded=True, file=str(path))


def doctor(test=False):
    tools = {name: shutil.which(name) for name in ("ffmpeg", "ffprobe", "node", "blender")}
    result = dict(system=platform.system(), architecture=platform.machine(),
                  python=platform.python_version(), tools=tools,
                  available_GiB=round(shutil.disk_usage(Path.cwd()).free/2**30, 1))
    if test:
        if not tools["ffmpeg"] or not tools["ffprobe"]:
            raise ValueError("Install FFmpeg with ffprobe first")
        with tempfile.TemporaryDirectory() as folder:
            sample = Path(folder)/"demo.mp4"
            ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=1",
               "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
               "-c:v", "libx264", "-c:a", "aac", sample)
            check(sample, [320, 180], 24, 24, 1)
            result["test"] = "Passed local H.264/AAC encode and decode, 24 frames"
    return result


def workspace(folder):
    folder = folder.resolve()
    for name in ("Footage", "References", "Music", "Projects", "Exports", "Preferences"):
        if (folder/name).is_symlink():
            raise ValueError(f"Choose a workspace without a linked {name} directory")
        (folder/name).mkdir(parents=True, exist_ok=True)
    prefs = folder/"Preferences"/"style.md"
    if not prefs.exists():
        with prefs.open("x", encoding="utf-8") as f:
            f.write("# My editing preferences\n\n## Across projects\n\n## By style\n")
    return dict(workspace=str(folder), preferences=str(prefs))


def scan(folder):
    rows = []
    for path in sorted(folder.iterdir()):
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in MEDIA | STILLS:
            continue
        try:
            rows.append(dict(file=path.name, **info(path)))
        except ValueError as err:
            rows.append(dict(file=path.name, error=str(err)))
    return rows


def sheet(path, output):
    meta = info(path)
    if not meta["seconds"] or output.suffix.lower() != ".jpg":
        raise ValueError("Use a timed video and a new .jpg output")
    filters = (f"fps=12/{meta['seconds']},scale=320:240:force_original_aspect_ratio=decrease,"
               "pad=320:240:(ow-iw)/2:(oh-ih)/2,setsar=1,tile=4x3:padding=4:color=black")
    ff("-protocol_whitelist", "file", "-i", path.resolve(), "-map", f"0:{meta['stream']}",
       "-an", "-vf", filters, "-frames:v", "1", "-q:v", "3", output.resolve())
    return dict(sheet=str(output.resolve(strict=True)), approximate_step=meta["seconds"]/12)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_subparsers(dest="mode", required=True)
    modes.add_parser("doctor").add_argument("--test", action="store_true")
    for name in ("init", "scan", "sheet", "check"):
        q = modes.add_parser(name)
        q.add_argument("path", type=Path)
        if name == "sheet":
            q.add_argument("output", type=Path)
        if name == "check":
            q.add_argument("--size", nargs=2, type=int)
            q.add_argument("--frames", type=int)
            q.add_argument("--fps")
            q.add_argument("--audio", type=int)
    a = p.parse_args()
    if a.mode == "doctor":
        return doctor(a.test)
    if a.mode == "init":
        return workspace(a.path)
    if a.mode == "scan":
        return scan(a.path)
    if a.mode == "sheet":
        return sheet(a.path, a.output)
    return check(a.path, a.size, a.frames, a.fps, a.audio)


def cli(fn):
    try:
        print(json.dumps(fn(), indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError, RuntimeError) as e:
        sys.exit(f"Video Studio: {e}")


if __name__ == "__main__":
    cli(main)
