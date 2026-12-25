"""Vérification géométrique ORB du meilleur candidat."""

import subprocess
import tempfile
from pathlib import Path

from tracevideo.db import connect
from tracevideo.visual import orb_inliers


def verify_candidate(query, video_id, ref_ms):
    """Compare la première image de la requête à l'image source la plus proche."""
    with connect() as db:
        row = db.execute(
            "SELECT path FROM frames WHERE video_id=%s ORDER BY abs(t_ms - %s) LIMIT 1",
            (video_id, ref_ms),
        ).fetchone()
    if not row:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        frame = Path(tmp) / "q.jpg"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(query), "-frames:v", "1", str(frame)],
            check=True,
            timeout=60,
        )
        return orb_inliers(frame, row[0])
