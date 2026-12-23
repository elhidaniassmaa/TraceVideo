"""Phase 10 : variantes annotées et métriques Hit@1, Hit@5, MRR, rejet.

Les vidéos doivent déjà être indexées. Des vidéos ABSENTES de l'archive,
placées dans --unknown, mesurent la capacité de rejet.
"""

import argparse
import csv
import subprocess
import tempfile
import time
from pathlib import Path

from tracevideo.db import connect
from tracevideo.search import search

VARIANTS = {
    "copie": [],
    "compression": ["-crf", "40"],
    "recadrage": ["-vf", "crop=trunc(iw*0.4)*2:trunc(ih*0.4)*2"],
    "luminosite": ["-vf", "eq=brightness=0.15"],
    "redimension": ["-vf", "scale=320:-2"],
    "logo": ["-vf", "drawbox=x=10:y=10:w=iw/6:h=ih/8:color=red:t=fill"],
    "bruit_audio": ["-af", "volume=0.6,highpass=f=200,lowpass=f=5000"],
}


def make_variant(source, target, options, start=2, length=8):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(length),
         "-i", str(source), *options, "-c:v", "libx264", "-c:a", "aac", str(target)],
        check=True,
        timeout=600,
    )  # fmt: skip


def rank_of(candidates, video_id):
    ids = [c["video_id"] for c in candidates]
    return ids.index(video_id) + 1 if video_id in ids else 0


def metrics(ranks):
    n = len(ranks) or 1
    return {
        "n": len(ranks),
        "hit@1": sum(r == 1 for r in ranks) / n,
        "hit@5": sum(0 < r <= 5 for r in ranks) / n,
        "mrr": sum(1 / r for r in ranks if r) / n,
    }


def evaluate(method="cft", unknown=None, out="outputs/evaluation.csv"):
    with connect() as db:
        videos = db.execute("SELECT video_id, path FROM media_files").fetchall()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, options in VARIANTS.items():
            ranks, errors, latencies = [], [], []
            for video_id, path in videos:
                query = Path(tmp) / f"{name}_{video_id}.mp4"
                make_variant(path, query, options)
                start = time.perf_counter()
                result = search(query, method)
                latencies.append(time.perf_counter() - start)
                ranks.append(rank_of(result["candidates"], video_id))
                if ranks[-1] == 1:
                    found = result["candidates"][0]["ref_start_ms"]
                    errors.append(abs(found - 2000))
            rows.append(
                {
                    "variant": name,
                    **metrics(ranks),
                    "mae_ms": sum(errors) / len(errors) if errors else None,
                    "latency_s": round(sum(latencies) / max(len(latencies), 1), 2),
                }
            )
    if unknown:
        files = [p for p in Path(unknown).iterdir() if p.is_file()]
        rejected = sum(not search(p, method)["found"] for p in files)
        rows.append(
            {"variant": "inconnues", "n": len(files),
             "rejection_rate": rejected / max(len(files), 1)}
        )  # fmt: skip
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fields = ["variant", "n", "hit@1", "hit@5", "mrr", "mae_ms", "latency_s",
              "rejection_rate"]  # fmt: skip
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", default="cft")
    parser.add_argument("--unknown")
    args = parser.parse_args()
    for row in evaluate(args.method, args.unknown):
        print(row)
