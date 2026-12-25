"""Phases 7 à 9 : assemble la fiche de preuves."""

from tracevideo.db import connect
from tracevideo.orbcheck import verify_candidate
from tracevideo.search import search
from tracevideo.subtitles import parse_subtitles
from tracevideo.verify import check_context, compare_cues, transcribe

AUDIO_EXT = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def reference_transcript(video_id):
    """Transcrit la vidéo source une seule fois, puis réutilise le résultat."""
    query = (
        "SELECT start_ms, end_ms, text FROM subtitles "
        "WHERE video_id=%s AND origin='whisper' ORDER BY start_ms"
    )
    with connect() as db:
        rows = db.execute(query, (video_id,)).fetchall()
        if rows:
            return [
                dict(zip(("start_ms", "end_ms", "text"), x, strict=True)) for x in rows
            ]
        source = db.execute(
            "SELECT path FROM media_files WHERE video_id=%s AND has_audio",
            (video_id,),
        ).fetchone()
        cues = transcribe(source[0]) if source else []
        for c in cues:
            db.execute(
                "INSERT INTO subtitles (video_id, start_ms, end_ms, text, origin) "
                "VALUES (%s,%s,%s,%s,'whisper')",
                (video_id, c["start_ms"], c["end_ms"], c["text"]),
            )
    return cues


def analyze(path, caption="", subtitles="", query_id=None):
    result = search(path)
    report = {**result, "anomalies": [], "status": "Vérification humaine recommandée"}
    if not result["found"]:
        report["status"] = "Aucune source fiable dans l'archive"
        return report
    best = result["candidates"][0]
    if path.suffix.lower() not in AUDIO_EXT and best["visual"]:
        report["orb_inliers"] = verify_candidate(
            path, best["video_id"], best["ref_start_ms"]
        )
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
    suffix = path.suffix.lower()
    provided = parse_subtitles(subtitles) if subtitles else []
    cues = provided
    spoken = bool(provided)
    try:
        if not cues and suffix not in AUDIO_EXT | IMAGE_EXT:
            heard = transcribe(path)
            cues, spoken = heard, bool(heard)
            if heard:
                report["transcription"] = " ".join(c["text"] for c in heard)
        if cues and not reference:
            reference = reference_transcript(best["video_id"])
    except ImportError:
        report["warning"] = "Whisper absent : lancez uv sync --extra ai."
    except Exception as exc:  # noqa: BLE001 - ex. vidéo sans piste audio
        report["warning"] = f"Transcription impossible : {type(exc).__name__}"
    if cues and reference:
        offset = best.get("ref_start_ms", 0)
        report["anomalies"] += compare_cues(reference, cues, offset)
    elif cues:
        report["warning"] = "Pas de texte de référence : paroles non comparées."
    elif not spoken:
        report["warning"] = "Pas de parole fiable détectée : texte non comparé."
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
    if query_id:
        with connect() as db:
            db.execute("DELETE FROM anomalies WHERE query_id=%s", (query_id,))
            db.cursor().executemany(
                "INSERT INTO anomalies (query_id, type, position_ms, original, "
                "suspect, score, justification) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                [
                    (
                        query_id,
                        a["type"],
                        a.get("position_ms", 0),
                        a.get("original"),
                        a.get("suspect"),
                        a.get("score"),
                        a.get("justification"),
                    )
                    for a in report["anomalies"]
                ],
            )
    return report
