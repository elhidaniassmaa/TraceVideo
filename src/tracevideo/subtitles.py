"""Phase 3 : lecture SRT/VTT et OCR des sous-titres incrustés."""

import re
import subprocess

TIME = re.compile(r"(?:(\d+):)?(\d{2}):(\d{2})[.,](\d{3})")


def _ms(text):
    h, m, s, ms = TIME.search(text).groups()
    return ((int(h or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms)


def parse_subtitles(content):
    cues = []
    for block in re.split(r"\n\s*\n", content.replace("\r\n", "\n")):
        lines = block.strip().split("\n")
        for i, line in enumerate(lines):
            if "-->" in line:
                start, end = line.split("-->")
                text = " ".join(lines[i + 1 :])
                text = re.sub(r"<[^>]+>|\{[^}]+\}", "", text).strip()
                if text:
                    cues.append(
                        {"start_ms": _ms(start), "end_ms": _ms(end), "text": text}
                    )
                break
    return sorted(cues, key=lambda c: c["start_ms"])


def ocr_frames(frames, lang="fra+eng"):
    """OCR du tiers inférieur de chaque image (nécessite le programme tesseract)."""
    import cv2

    cues = []
    for t_ms, path in frames:
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        crop = image[image.shape[0] * 2 // 3 :]
        crop = cv2.resize(crop, None, fx=2, fy=2)
        _, binary = cv2.threshold(crop, 200, 255, cv2.THRESH_BINARY_INV)
        data = cv2.imencode(".png", binary)[1].tobytes()
        out = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", lang, "--psm", "6"],
            input=data,
            capture_output=True,
            check=True,
            timeout=60,
        )
        text = " ".join(out.stdout.decode("utf-8", "ignore").split())
        if len(text) < 4:
            continue
        if cues and cues[-1]["text"] == text:
            cues[-1]["end_ms"] = t_ms + 1000
        else:
            cues.append({"start_ms": t_ms, "end_ms": t_ms + 1000, "text": text})
    return cues
