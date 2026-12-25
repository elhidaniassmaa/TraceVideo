"""Phase 2 : ingestion d'un manifeste CSV avec contrôle qualité et déduplication."""

import argparse
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

from tracevideo.db import connect, migrate
from tracevideo.media import probe

RAW_DIR = Path("data/raw")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def add_video(db, path, row):
    """Retourne (video_id, True) ou (id_existant, False) si le fichier est connu."""
    path = Path(path)
    file_hash = sha256(path)
    found = db.execute(
        "SELECT video_id FROM media_files WHERE file_hash = %s", (file_hash,)
    ).fetchone()
    if found:
        return found[0], False
    if not (row.get("license") or "").strip():
        raise ValueError("Licence manquante")
    info = probe(path)
    source = db.execute(
        "INSERT INTO sources (name) VALUES (%s) "
        "ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name RETURNING id",
        (row.get("source") or "local",),
    ).fetchone()[0]
    video_id = db.execute(
        "INSERT INTO videos (source_id, title, source_url, license, language, "
        "location, event_date, publication_date, metadata_status) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
        (
            source,
            row.get("title") or path.stem,
            row.get("source_url") or None,
            row["license"],
            row.get("language") or None,
            row.get("location") or None,
            row.get("event_date") or None,
            row.get("publication_date") or None,
            row.get("metadata_status") or "unknown",
        ),
    ).fetchone()[0]
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / f"{file_hash[:16]}{path.suffix.lower()}"
    if not target.exists():
        shutil.copy2(path, target)
    db.execute(
        "INSERT INTO media_files VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (
            video_id,
            str(target),
            file_hash,
            path.stat().st_size,
            info["duration_ms"],
            info["width"],
            info["height"],
            info["has_audio"],
        ),
    )
    db.execute(
        "INSERT INTO quality_checks (video_id, scope, name, result, value) "
        "VALUES (%s,'media','duration_s','measured',%s)",
        (video_id, round(info["duration_ms"] / 1000, 3)),
    )
    db.execute(
        "INSERT INTO quality_checks (video_id, scope, name, result) "
        "VALUES (%s,'media','audio',%s)",
        (video_id, "present" if info["has_audio"] else "absent"),
    )
    return video_id, True


def ingest(manifest):
    """Manifeste CSV ; la colonne 'file' est relative au dossier du manifeste."""
    migrate()
    manifest = Path(manifest)
    stats = {"accepted": 0, "duplicates": 0, "rejected": 0}
    with connect() as db, open(manifest, newline="", encoding="utf-8") as f:
        run = db.execute("INSERT INTO ingestion_runs DEFAULT VALUES RETURNING id")
        run_id = run.fetchone()[0]
        for row in csv.DictReader(f):
            path = manifest.parent / row["file"]
            try:
                with db.transaction():
                    video_id, new = add_video(db, path, row)
                    if new and row.get("subtitles"):
                        add_subtitles(db, video_id, manifest.parent / row["subtitles"])
                stats["accepted" if new else "duplicates"] += 1
                db.execute(
                    "INSERT INTO processing_jobs (video_id, kind, status, detail, "
                    "finished_at) VALUES (%s,'ingestion',%s,%s,now())",
                    (video_id, "accepted" if new else "duplicate", row["file"]),
                )
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                stats["rejected"] += 1
                db.execute(
                    "INSERT INTO processing_jobs (kind, status, detail, finished_at) "
                    "VALUES ('ingestion','rejected',%s,now())",
                    (f"{row['file']}: {exc}",),
                )
                db.execute(
                    "INSERT INTO rejected_files (run_id, path, stage, reason) "
                    "VALUES (%s,%s,'ingestion',%s)",
                    (run_id, row["file"], str(exc)),
                )
        db.execute(
            "UPDATE ingestion_runs SET accepted=%s, duplicates=%s, rejected=%s "
            "WHERE id=%s",
            (*stats.values(), run_id),
        )
    return stats


def add_subtitles(db, video_id, path):
    from tracevideo.subtitles import parse_subtitles

    for cue in parse_subtitles(Path(path).read_text(encoding="utf-8-sig")):
        db.execute(
            "INSERT INTO subtitles (video_id, start_ms, end_ms, text, origin) "
            "VALUES (%s,%s,%s,%s,'file')",
            (video_id, cue["start_ms"], cue["end_ms"], cue["text"]),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    print(ingest(parser.parse_args().manifest))
