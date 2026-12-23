"""Phases 7 à 9 : assemble la fiche de preuves."""

from tracevideo.db import connect
from tracevideo.search import search
from tracevideo.subtitles import parse_subtitles
from tracevideo.verify import check_context, compare_cues

AUDIO_EXT = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def analyze(path, caption="", subtitles=""):
    result = search(path)
    report = {**result, "anomalies": [], "status": "Vérification humaine recommandée"}
    if not result["found"]:
        report["status"] = "Aucune source fiable dans l'archive"
        return report
    best = result["candidates"][0]
    with connect() as db:
        row = db.execute(
            "SELECT title, location, event_date, publication_date, metadata_status "
            "FROM videos WHERE id=%s",
            (best["video_id"],),
        ).fetchone()
        keys = ("title", "location", "event_date", "publication_date",
                "metadata_status")  # fmt: skip
        video = dict(zip(keys, row, strict=True))
        reference = [
            {"start_ms": s, "end_ms": e, "text": t}
            for s, e, t in db.execute(
                "SELECT start_ms, end_ms, text FROM subtitles WHERE video_id=%s "
                "AND origin='file' ORDER BY start_ms",
                (best["video_id"],),
            )
        ]
        has_audio_fingerprints = (
            db.execute(
                "SELECT 1 FROM audio_fingerprints WHERE video_id=%s LIMIT 1",
                (best["video_id"],),
            ).fetchone()
            is not None
        )
    report["source"] = {k: str(v) if v else None for k, v in video.items()}
    report["anomalies"] = check_context(caption, video)
    if subtitles:
        offset = best.get("ref_start_ms", 0)
        report["anomalies"] += compare_cues(
            reference, parse_subtitles(subtitles), offset
        )
        if not reference:
            report["warning"] = "Pas de sous-titres de référence : texte non comparé."
    suffix = path.suffix.lower()
    if (
        has_audio_fingerprints
        and suffix not in AUDIO_EXT | IMAGE_EXT
        and best["visual"] >= 0.9
        and best["audio"] < 0.02
    ):
        report["anomalies"].append(
            {
                "type": "audio",
                "position_ms": 0,
                "original": "piste de référence",
                "suspect": "piste différente ou absente",
                "score": best["audio"],
                "justification": "Images retrouvées mais son non reconnu.",
                "status": "to_verify",
            }
        )
    return report
