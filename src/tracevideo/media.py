import json
import subprocess
from pathlib import Path


def probe(path):
    args = [
        "ffprobe",
        "-v",
        "error",
        "-show_streams",
        "-show_format",
        "-of",
        "json",
        str(path),
    ]
    raw = subprocess.check_output(args, timeout=20)
    data = json.loads(raw)
    streams = data["streams"]
    videos = [
        s
        for s in streams
        if s["codec_type"] == "video"
        and not s.get("disposition", {}).get("attached_pic")
    ]
    ms = round(float(data["format"].get("duration", 0)) * 1000)
    if not videos or ms <= 0:
        raise ValueError("Invalid video or duration")
    v = videos[0]
    if min(v["width"], v["height"]) <= 0:
        raise ValueError("Invalid dimensions")
    return {
        "file": Path(path).name,
        "duration_ms": ms,
        "width": v["width"],
        "height": v["height"],
        "has_audio": any(s["codec_type"] == "audio" for s in streams),
    }
