"""Phase 3 : extraction des images et de l'audio avec horodatage."""

import subprocess
from pathlib import Path

import cv2
import numpy as np


def extract_frames(video, out_dir, fps=1.0):
    """Extrait des images et retourne [(t_ms, chemin)] sans images noires."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        old.unlink()
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps}",
         "-q:v", "3", str(out_dir / "%06d.jpg")],
        check=True,
        timeout=1800,
    )  # fmt: skip
    frames = []
    previous = None
    for i, path in enumerate(sorted(out_dir.glob("*.jpg"))):
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        small = cv2.resize(gray, (32, 32)).astype(np.int16)
        duplicate = previous is not None and np.abs(small - previous).mean() < 1.0
        if gray.mean() < 10 or duplicate:
            path.unlink()
            continue
        previous = small
        frames.append((int(i * 1000 / fps), path))
    return frames


def blur_score(path):
    """Variance du Laplacien : une valeur faible indique une image floue."""
    gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def extract_audio(media, out_wav, rate=22050):
    Path(out_wav).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(media), "-vn", "-ac", "1",
         "-ar", str(rate), str(out_wav)],
        check=True,
        timeout=1800,
    )  # fmt: skip
    return Path(out_wav)
