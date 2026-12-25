"""Transcrit les vidéos parlées (Whisper) et exporte un SRT par vidéo."""

import argparse
from pathlib import Path

from tracevideo.db import connect
from tracevideo.report import reference_transcript


def stamp(ms):
    seconds, milli = divmod(int(ms), 1000)
    minutes, sec = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours:02d}:{minute:02d}:{sec:02d},{milli:03d}"


def export(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {"videos": 0, "transcribed": 0, "empty": [], "dubious": []}
    with connect() as db:
        rows = db.execute(
            "SELECT v.id, m.has_audio FROM videos v "
            "JOIN media_files m ON m.video_id = v.id ORDER BY v.id"
        ).fetchall()
    for video_id, has_audio in rows:
        summary["videos"] += 1
        if not has_audio:
            continue
        cues = reference_transcript(video_id)
        target = out_dir / f"{video_id}.srt"
        with open(target, "w", encoding="utf-8") as f:
            f.writelines(
                f"{i}\n{stamp(cue['start_ms'])} --> {stamp(cue['end_ms'])}\n"
                f"{cue['text']}\n\n"
                for i, cue in enumerate(cues, start=1)
            )
        text = " ".join(c["text"] for c in cues).strip()
        if not cues or not text:
            summary["empty"].append(video_id)
            print(f"Vidéo {video_id}: transcription VIDE — à vérifier")
        elif len(text) < 20:
            summary["dubious"].append(video_id)
            print(f"Vidéo {video_id}: transcription douteuse ({len(text)} caractères)")
        else:
            summary["transcribed"] += 1
            print(f"Vidéo {video_id}: {len(cues)} segments -> {target}")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/processed/transcripts")
    print(export(parser.parse_args().out))
