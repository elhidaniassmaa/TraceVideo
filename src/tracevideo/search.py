"""Phase 7 : recherche par image, audio ou vidéo dans l'archive indexée."""

import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path

from tracevideo import audio, clip, visual
from tracevideo.align import align, fuse
from tracevideo.db import connect
from tracevideo.index import to_vector
from tracevideo.media import probe
from tracevideo.preprocess import extract_audio, extract_frames

# Seuils de départ : à calibrer avec tracevideo.evaluate sur VOS données.
MIN_VISUAL = 0.80
MIN_AUDIO = 0.05
MIN_AUDIO_VOTES = 8

CFT_SQL = """
SELECT f.video_id, f.t_ms,
       0.4 * (1 - (h.vec <=> %(hsv)s::vector))
     + 0.3 * (1 - (l.vec <=> %(lbp)s::vector))
     + 0.3 * (1 - (g.vec <=> %(hog)s::vector)) AS score,
       f.path
FROM frames f
JOIN image_features h ON h.frame_id = f.id AND h.kind = 'hsv'
JOIN image_features l ON l.frame_id = f.id AND l.kind = 'lbp'
JOIN image_features g ON g.frame_id = f.id AND g.kind = 'hog'
ORDER BY score DESC LIMIT %(k)s
"""

ONE_SQL = """
SELECT f.video_id, f.t_ms, 1 - (x.vec <=> %(vec)s::vector) AS score, f.path
FROM frames f
JOIN image_features x ON x.frame_id = f.id AND x.kind = %(kind)s
ORDER BY score DESC LIMIT %(k)s
"""


def nearest_frames(db, image_path, method="cft", k=20):
    if method == "clip":
        d = {"clip": to_vector(clip.embed(image_path))}
    else:
        d = {k: to_vector(v) for k, v in visual.describe(image_path).items()}
    if method == "cft":
        return db.execute(CFT_SQL, {**d, "k": k}).fetchall()
    params = {"vec": d[method], "kind": method, "k": k}
    return db.execute(ONE_SQL, params).fetchall()


def search_frames(db, frames, method="cft"):
    hits = []
    for t_ms, path in frames:
        for video_id, ref_t, score, _ in nearest_frames(db, path, method):
            hits.append((t_ms, video_id, ref_t, float(score)))
    return align(hits, len(frames))[:5]


def search_audio(db, path):
    prints = audio.fingerprint(audio.load(path))
    if not prints:
        return []
    wanted = {}
    for h, t in prints:
        wanted.setdefault(h, []).append(t)
    votes = Counter()
    rows = db.execute(
        "SELECT hash, video_id, t_ms FROM audio_fingerprints WHERE hash = ANY(%s)",
        (list(wanted),),
    )
    for h, video_id, ref_t in rows:
        for query_t in wanted[h]:
            votes[(video_id, round((ref_t - query_t) / 200))] += 1
    best = {}
    for (video_id, slot), count in votes.items():
        if count > best.get(video_id, (0, 0))[0]:
            best[video_id] = (count, slot * 200)
    length = max(t for _, t in prints)
    results = [
        {
            "video_id": video_id,
            "score": round(min(count / len(prints), 1.0), 4),
            "votes": count,
            "offset_ms": offset,
            "ref_start_ms": max(offset, 0),
            "ref_end_ms": offset + length,
        }
        for video_id, (count, offset) in best.items()
        if count >= MIN_AUDIO_VOTES
    ]
    return sorted(results, key=lambda r: -r["score"])[:5]


def search(path, method="cft", work_dir=None):
    """Détecte le type de fichier et lance la recherche adaptée."""
    path = Path(path)
    suffix = path.suffix.lower()
    vis, aud = [], []
    with tempfile.TemporaryDirectory() as tmp, connect() as db:
        work = Path(work_dir or tmp)
        if suffix in {".jpg", ".jpeg", ".png", ".bmp"}:
            vis = search_frames(db, [(0, path)], method)
        elif suffix in {".wav", ".mp3", ".flac", ".ogg", ".m4a"}:
            aud = search_audio(db, path)
        else:
            info = probe(path)
            vis = search_frames(db, extract_frames(path, work / "frames"), method)
            if info["has_audio"]:
                aud = search_audio(db, extract_audio(path, work / "a.wav"))
        candidates = fuse(vis, aud)
        for c in candidates:
            row = db.execute(
                "SELECT title, source_url FROM videos WHERE id=%s", (c["video_id"],)
            ).fetchone()
            c["title"], c["source_url"] = row
    # CLIP donne des scores élevés : seuil à régler sur vos données.
    minimum = 0.92 if method == "clip" else MIN_VISUAL
    found = any(c["visual"] >= minimum or c["audio"] >= MIN_AUDIO for c in candidates)
    return {"found": found, "candidates": candidates[:5]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--method", default="cft",
                        choices=["cft", "hsv", "lbp", "hog", "phash", "clip"])  # fmt: skip
    args = parser.parse_args()
    print(json.dumps(search(args.file, args.method), indent=2, ensure_ascii=False))
