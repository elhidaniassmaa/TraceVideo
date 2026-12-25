"""Recalcule les durées réelles (ffprobe) des vidéos déjà ingérées."""

from tracevideo.db import connect, migrate
from tracevideo.media import probe


def fix_durations():
    migrate()
    checked = corrected = failed = 0
    with connect() as db:
        rows = db.execute(
            "SELECT video_id, path, duration_ms FROM media_files ORDER BY video_id"
        ).fetchall()
        for video_id, path, old_ms in rows:
            try:
                info = probe(path)
            except Exception as exc:  # noqa: BLE001 - fichier illisible
                failed += 1
                print(f"Vidéo {video_id}: probe impossible ({exc})")
                continue
            checked += 1
            if info["duration_ms"] != old_ms:
                db.execute(
                    "UPDATE media_files SET duration_ms=%s WHERE video_id=%s",
                    (info["duration_ms"], video_id),
                )
                db.execute(
                    "INSERT INTO quality_checks (video_id, scope, name, result, value) "
                    "VALUES (%s,'media','duration','corrected',%s)",
                    (video_id, round(info["duration_ms"] / 1000, 3)),
                )
                corrected += 1
                print(f"Vidéo {video_id}: {old_ms} ms -> {info['duration_ms']} ms")
    return {"checked": checked, "corrected": corrected, "failed": failed}


if __name__ == "__main__":
    print(fix_durations())
