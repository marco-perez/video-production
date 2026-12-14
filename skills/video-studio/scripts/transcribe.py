#!/usr/bin/env python3
"""Optional word timings from one local recording. Default to offline models."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
from studio import cli


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("cache", type=Path)
    p.add_argument("--model", choices=["tiny", "base", "small", "medium"], default="small")
    p.add_argument("--language", help="Optional language code such as en or es")
    p.add_argument("--download-model", action="store_true")
    args = p.parse_args()
    path = args.source.resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in {
        ".wav", ".mp3", ".m4a", ".flac", ".aac", ".mov", ".mp4", ".m4v", ".webm", ".mkv", ".ogg"
    }:
        raise ValueError("Use a local recording or an extracted audio track")
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            digest.update(chunk)
    try:
        version = importlib.metadata.version("faster-whisper")
    except importlib.metadata.PackageNotFoundError:
        raise ValueError("Install faster-whisper in a separate environment. See references/setup.md")
    recipe = dict(sha256=digest.hexdigest(), model=args.model, language=args.language,
                  backend=version, settings="cpu-int8-word-v1")
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()
    dest = args.cache.resolve() / (key + ".json")
    if dest.exists():
        saved = json.loads(dest.read_text(encoding="utf-8"))
        if saved.get("recipe") != recipe or not isinstance(saved.get("words"), list):
            raise ValueError("Unexpected cache contents. Inspect the existing transcript.")
        return dict(transcript=str(dest), cached=True)
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    if not args.download_model:
        os.environ["HF_HUB_OFFLINE"] = "1"
    from faster_whisper import WhisperModel
    model = WhisperModel(args.model, device="cpu", compute_type="int8",
                         local_files_only=not args.download_model)
    segments, result = model.transcribe(str(path), language=args.language, word_timestamps=True)
    words = [dict(text=w.word, start=w.start, end=w.end, probability=w.probability)
             for segment in segments for w in (segment.words or [])]
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("x", encoding="utf-8") as f:
        json.dump(dict(recipe=recipe, language=result.language, words=words),
                  f, ensure_ascii=False, allow_nan=False, indent=2)
    return dict(transcript=str(dest), cached=False, word_count=len(words))


if __name__ == "__main__":
    cli(main)
