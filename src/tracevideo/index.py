"""Phase 6 : calcul et stockage des caractéristiques (incrémental)."""

import argparse
import tempfile
from pathlib import Path

from tracevideo import audio, visual
from tracevideo.db import connect, migrate
from tracevideo.preprocess import extract_audio, extract_frames
from tracevideo.subtitles import ocr_frames

FRAMES_DIR = Path("data/processed/frames")


def to_vector(values):
    return "[" + ",".join(f"{float(x):.6f}" for x in values) + "]"


def index_video(db, video_id, path, has_audio, ocr=False):
    for table in ("frames", "audio_segments", "audio_fingerprints"):
        db.execute(f"DELETE FROM {table} WHERE video_id = %s", (video_id,))
    frames = extract_frames(path, FRAMES_DIR / str(video_id))
    for t_ms, frame in frames:
        frame_id = db.execute(
            "INSERT INTO frames (video_id, t_ms, path) VALUES (%s,%s,%s) RETURNING id",
            (video_id, t_ms, str(frame)),
        ).fetchone()[0]
        for kind, vec in visual.describe(frame).items():
            db.execute(
                "INSERT INTO image_features VALUES (%s,%s,%s,%s::vector)",
                (frame_id, kind, visual.VERSION, to_vector(vec)),
            )
    if has_audio:
        with tempfile.TemporaryDirectory() as tmp:
            signal = audio.load(extract_audio(path, Path(tmp) / "a.wav"))
        for start, vec in audio.segments(signal):
            db.execute(
                "INSERT INTO audio_segments (video_id, start_ms, version, mfcc) "
                "VALUES (%s,%s,%s,%s::vector)",
                (video_id, start, audio.VERSION, to_vector(vec)),
            )
        with db.cursor() as cur:
            cur.executemany(
                "INSERT INTO audio_fingerprints VALUES (%s,%s,%s)",
                [(h, video_id, t) for h, t in audio.fingerprint(signal)],
            )
    if ocr:
        db.execute(
            "DELETE FROM subtitles WHERE video_id=%s AND origin='ocr'", (video_id,)
        )
        for cue in ocr_frames(frames):
            db.execute(
                "INSERT INTO subtitles (video_id, start_ms, end_ms, text, origin) "
                "VALUES (%s,%s,%s,%s,'ocr')",
                (video_id, cue["start_ms"], cue["end_ms"], cue["text"]),
            )


def index_pending(force=False, ocr=False):
    """Indexe les vidéos non traitées ; une erreur n'arrête pas les autres."""
    migrate()
    done, failed = 0, 0
    with connect() as db:
        rows = db.execute(
            "SELECT v.id, m.path, m.has_audio FROM videos v "
            "JOIN media_files m ON m.video_id = v.id "
            "WHERE v.processing_status <> 'indexed' OR %s ORDER BY v.id",
            (force,),
        ).fetchall()
        db.commit()
        for video_id, path, has_audio in rows:
            try:
                with db.transaction():
                    index_video(db, video_id, path, has_audio, ocr)
                status, done = "indexed", done + 1
                frames = db.execute(
                    "SELECT count(*) FROM frames WHERE video_id=%s", (video_id,)
                ).fetchone()[0]
                db.execute(
                    "INSERT INTO processing_jobs (video_id, kind, status, detail, "
                    "finished_at) VALUES (%s,'indexing','done',%s,now())",
                    (video_id, f"{frames} images"),
                )
            except Exception as exc:  # noqa: BLE001 - reprise au prochain lancement
                status, failed = "failed", failed + 1
                db.execute(
                    "INSERT INTO processing_jobs (video_id, kind, status, detail, "
                    "finished_at) VALUES (%s,'indexing','failed',%s,now())",
                    (video_id, str(exc)),
                )
                print(f"Vidéo {video_id}: {exc}")
            db.execute(
                "UPDATE videos SET processing_status=%s WHERE id=%s",
                (status, video_id),
            )
            db.commit()
    return {"indexed": done, "failed": failed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--ocr", action="store_true")
    args = parser.parse_args()
    print(index_pending(args.force, args.ocr))
