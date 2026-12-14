#!/usr/bin/env python3
"""Render a small, reviewed SDR shot list to a new MP4."""
import argparse
import json
import math
from pathlib import Path
import tempfile
import shutil
from studio import MEDIA, STILLS, cli, ff, info, check


def fields(obj, allowed):
    if not isinstance(obj, dict) or set(obj) - set(allowed.split()):
        raise ValueError(f"Expected only these fields: {allowed}")


def number(n, lo, hi):
    if type(n) not in (float, int) or not math.isfinite(n) or not lo <= n <= hi:
        raise ValueError(f"Expected a number in [{lo}, {hi}], got {n!r}")
    return n


def render(plan, output):
    plan = plan.resolve(strict=True)
    data = json.loads(plan.read_text(encoding="utf-8"))
    fields(data, "fps size audio shots")
    fps = data["fps"]
    w, h = data["size"]
    sound = data["audio"]
    if type(fps) is not int or not 1 <= fps <= 60:
        raise ValueError("Use an integer fps from 1 to 60")
    if any(type(n) is not int or n % 2 or not 16 <= n <= 4096 for n in (w, h)):
        raise ValueError("Use even dimensions from 16 to 4096")
    if sound not in ("source", "silent"):
        raise ValueError("Choose source or silent audio")
    shots = data["shots"]
    if not isinstance(shots, list) or not 1 <= len(shots) <= 40:
        raise ValueError("Use 1–40 shots per assembly")
    if output.exists() or output.is_symlink() or output.suffix.lower() != ".mp4":
        raise ValueError("Use a new .mp4 output path")
    args, filters, pictures, tracks = [], [], [], []
    total = 0
    for i, shot in enumerate(shots):
        fields(shot, "file start frames speed mute fit")
        path = (plan.parent/shot["file"]).resolve(strict=True)
        still = path.suffix.lower() in STILLS
        if path.suffix.lower() not in MEDIA | STILLS:
            raise ValueError("Unsupported media extension")
        meta = info(path)
        if meta["transfer"] in ("smpte2084", "arib-std-b67"):
            raise ValueError(f"Use a reviewed HDR workflow for {path.name}")
        start = number(shot.get("start", 0), 0, 86400)
        speed = number(shot.get("speed", 1), 0.125, 32)
        frames = shot["frames"]
        if type(frames) is not int or frames < 1:
            raise ValueError("Use a positive integer output frame count")
        seconds = frames / fps
        total += frames
        mute = shot.get("mute", False)
        if type(mute) is not bool:
            raise ValueError("mute must be true or false")
        live = sound == "source" and not mute and meta["audio"]
        if live and (speed != 1 or meta["audio"] != 1 or meta["channels"] not in (1, 2) or
                     abs(meta["audio_start"] - meta["start"]) > 1/fps):
            raise ValueError("Review audio separately for speed changes, multi-track or offset sources")
        args.extend(["-protocol_whitelist", "file"])
        if still:
            if start or speed != 1:
                raise ValueError("Stills have no start offset or speed")
            args.extend(["-loop", "1", "-framerate", str(fps), "-t", str(seconds)])
        else:
            if start + seconds * speed > meta["seconds"] + 0.000001:
                raise ValueError(f"Shot {i+1} exceeds {path.name}")
            args.extend(["-ss", str(start), "-t", str(seconds * speed)])
        args.extend(["-i", str(path)])
        fit = shot.get("fit", "contain")
        if fit == "contain":
            scale = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
        elif fit == "cover":
            scale = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        else:
            raise ValueError("Choose contain or cover")
        filters.append(f"[{i}:{meta['stream']}]settb=AVTB,setpts=(PTS-STARTPTS)/{speed},"
                       f"fps={fps},{scale},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1,"
                       f"trim=end_frame={frames},setpts=N/({fps}*TB)[v{i}]")
        pictures.append(f"[v{i}]")
        if sound == "source":
            source = f"[{i}:a:0]aresample=48000" if live else "anullsrc=r=48000:cl=stereo"
            if live and meta["channels"] == 1:
                source += ",pan=stereo|c0=c0|c1=c0"
            samples = round(total*48000/fps) - round((total-frames)*48000/fps)
            filters.append(f"{source},aformat=channel_layouts=stereo,apad,atrim=end_sample={samples},"
                           f"asetpts=N/SR/TB[a{i}]")
            tracks.append(f"[a{i}]")
    filters.append("".join(pictures)+f"concat=n={len(shots)}:v=1:a=0[v]")
    if tracks:
        filters.append("".join(tracks)+f"concat=n={len(shots)}:v=0:a=1[a]")
    args.extend(["-filter_complex", ";".join(filters), "-map", "[v]"])
    if tracks:
        args.extend(["-map", "[a]", "-c:a", "aac", "-b:a", "192k"])
    output = output.absolute()
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        candidate = Path(d)/"render.mp4"
        ff(*args, "-c:v", "libx264", "-crf", "18", "-r", str(fps), "-movflags", "+faststart",
           "-map_metadata", "-1", candidate)
        result = check(candidate, [w,h], total, fps, int(bool(tracks)))
        with candidate.open("rb") as src, output.open("xb") as dest:
            shutil.copyfileobj(src, dest)
    return dict(result, file=str(output))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    return render(args.plan, args.output)


if __name__ == "__main__":
    cli(main)
