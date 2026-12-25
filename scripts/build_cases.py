"""Construit data/requetes et cas.csv à partir des vidéos références."""

import argparse
import csv
import re
import subprocess
from pathlib import Path

from tracevideo.db import connect

OUT = Path("data/requetes")
FIELDS = ["file", "caption", "subtitles", "expected"]


def run(args):
    subprocess.run(args, check=True, timeout=600)


def reference_pick():
    with connect() as db:
        rows = db.execute(
            "SELECT m.path, m.duration_ms, m.has_audio FROM media_files m "
            "JOIN videos v ON v.id = m.video_id ORDER BY m.video_id"
        ).fetchall()
    return rows


def whisper_cues():
    with connect() as db:
        row = db.execute(
            "SELECT video_id FROM subtitles WHERE origin IN ('whisper','file') "
            "ORDER BY video_id LIMIT 1"
        ).fetchone()
        if not row:
            return None, []
        text = db.execute(
            "SELECT text FROM subtitles WHERE video_id=%s "
            "AND origin IN ('whisper','file') ORDER BY start_ms",
            (row[0],),
        ).fetchall()
    return row[0], [r[0] for r in text]


def make_video(dst, args, audio=None):
    cmd = ["ffmpeg", "-v", "error", "-y", *args]
    if audio:
        cmd += ["-f", "lavfi", "-i", audio, "-shortest"]
    cmd += ["-pix_fmt", "yuv420p", str(dst)]
    run(cmd)


def build(limit_seconds=30):
    OUT.mkdir(parents=True, exist_ok=True)
    refs = reference_pick()
    if not refs:
        raise SystemExit("Aucune vidéo référence : ingérez d'abord l'archive.")
    src = Path(refs[0][0])
    total_ms = refs[0][1]
    start = max(total_ms // 1000 // 2, 0)
    span = min(limit_seconds, max(total_ms // 1000 - start, 4))
    cases = []

    make_video(
        OUT / "copie_extait.mp4", ["-ss", str(start), "-t", str(span), "-i", str(src)]
    )
    make_video(
        OUT / "copie_compressee.mp4",
        ["-ss", str(start), "-t", str(span), "-i", str(src), "-b:v", "300k"],
    )
    make_video(
        OUT / "copie_recadree.mp4",
        [
            "-ss",
            str(start),
            "-t",
            str(span),
            "-i",
            str(src),
            "-vf",
            "crop=iw*0.8:ih*0.8,scale=iw:ih",
        ],
    )
    make_video(
        OUT / "copie_son_remplace.mp4",
        ["-ss", str(start), "-t", str(span), "-i", str(src), "-an"],
        audio="sine=440",
    )
    for name in ("copie_extait", "copie_compressee", "copie_recadree"):
        cases.append(
            {
                "file": f"{name}.mp4",
                "caption": "",
                "subtitles": "",
                "expected": "found_clean",
            }
        )
    cases.append(
        {
            "file": "copie_son_remplace.mp4",
            "caption": "",
            "subtitles": "",
            "expected": "found_audio",
        }
    )

    video_id, cues = whisper_cues()
    base = " ".join(cues[:3]) or "Reportage d actualite"
    numeric = re.sub(r"\d+", lambda m: str(int(m.group()) + 1), base, count=1)
    if numeric == base:
        numeric = f"{base} 3000"
    negated = base.split()
    if len(negated) > 1:
        negated.insert(1, "pas")
        negated = " ".join(negated)
    else:
        negated = f"{base} pas"
    for name, text in (("srt_nombre", numeric), ("srt_negation", negated)):
        srt = OUT / f"{name}.srt"
        srt.write_text(
            f"1\n00:00:00,500 --> 00:00:04,500\n{text}\n\n",
            encoding="utf-8",
        )
        cases.append(
            {
                "file": "copie_extait.mp4",
                "caption": "",
                "subtitles": f"{name}.srt",
                "expected": "anomaly:numeric"
                if name.startswith("srt_nombre")
                else "anomaly:negation",
            }
        )

    unknowns = [
        (
            "inconnue_1.mp4",
            ["-f", "lavfi", "-i", "testsrc2=size=320x240:rate=10", "-t", "8"],
            "sine=300",
        ),
        (
            "inconnue_2.mp4",
            ["-f", "lavfi", "-i", "mandelbrot=size=320x240:rate=10", "-t", "8"],
            "sine=500",
        ),
        (
            "inconnue_3.mp4",
            ["-f", "lavfi", "-i", "cellauto=size=320x240:rate=10", "-t", "8"],
            "sine=700",
        ),
    ]
    for name, args, tone in unknowns:
        make_video(OUT / name, args, audio=tone)
        cases.append(
            {"file": name, "caption": "", "subtitles": "", "expected": "not_found"}
        )

    extra = Path("data/requetes_extra")
    if extra.is_dir():
        for path in sorted(extra.iterdir()):
            if path.suffix.lower() in {".mp4", ".webm", ".mov", ".mkv"}:
                target = OUT / f"inconnue_{path.name}"
                target.write_bytes(path.read_bytes())
                cases.append(
                    {
                        "file": target.name,
                        "caption": "",
                        "subtitles": "",
                        "expected": "not_found",
                    }
                )

    with connect() as db:
        location = db.execute(
            "SELECT v.location FROM videos v WHERE v.location IS NOT NULL "
            "ORDER BY v.id LIMIT 1"
        ).fetchone()
        date = db.execute(
            "SELECT coalesce(v.event_date, v.publication_date) FROM videos v "
            "WHERE v.event_date IS NOT NULL OR v.publication_date IS NOT NULL "
            "ORDER BY v.id LIMIT 1"
        ).fetchone()
    place = "Casablanca"
    if location and place.lower() in location[0].lower():
        place = "Rabat"
    cases.append(
        {
            "file": "copie_extait.mp4",
            "caption": f"Inondations à {place}, vidéo authentique.",
            "subtitles": "",
            "expected": "anomaly:location" if location else "non_testable",
        }
    )
    year = (date[0].year + 2) if date else None
    cases.append(
        {
            "file": "copie_extait.mp4",
            "caption": (f"Événement en janvier {year}." if year else ""),
            "subtitles": "",
            "expected": "anomaly:chronology" if date else "non_testable",
        }
    )

    with open(OUT / "cas.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(cases)
    return {"cases": len(cases), "source": str(src), "texte_reference_video": video_id}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=30)
    print(build(parser.parse_args().seconds))
