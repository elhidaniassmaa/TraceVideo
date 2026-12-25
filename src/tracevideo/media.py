import json
import re
import subprocess
from pathlib import Path

TIME_RE = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")


def decoded_duration(path):
    """Durée réellement décodable : dernière position « time= » de ffmpeg."""
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-i", str(path), "-map", "0", "-f", "null", "-"],
        capture_output=True,
        text=True,
        errors="ignore",
        timeout=300,
        check=False,
    )
    seconds = 0.0
    for hours, minutes, secs in TIME_RE.findall(result.stderr):
        seconds = max(seconds, int(hours) * 3600 + int(minutes) * 60 + float(secs))
    return seconds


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
    ms = round(decoded_duration(path) * 1000)
    if ms <= 0:
        # Certains conteneurs webm annoncent une durée de format aberrante :
        # on retient alors la plus petite durée positive connue.
        durations = []
        for source in (
            data["format"].get("duration"),
            videos[0].get("duration") if videos else None,
        ):
            try:
                value = float(source)
            except (TypeError, ValueError):
                continue
            if value > 0:
                durations.append(value)
        ms = round(min(durations) * 1000) if durations else 0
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
