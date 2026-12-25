"""Ajoute une vidéo référence personnelle au manifeste, sans métadonnées inventées."""

import argparse
import csv
from pathlib import Path

FIELDS = [
    "file",
    "title",
    "source",
    "source_url",
    "license",
    "language",
    "location",
    "event_date",
    "publication_date",
    "metadata_status",
    "subtitles",
]


def add(path, title, source, license_text, language=None):
    path = Path(path)
    manifest = Path("data/metadata/manifest_wm.csv")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    rows = {}
    if manifest.is_file():
        with open(manifest, newline="", encoding="utf-8") as f:
            rows = {r["file"]: r for r in csv.DictReader(f)}
    if path.name not in rows:
        rows[path.name] = {
            "file": path.name,
            "title": title,
            "source": source,
            "source_url": "",
            "license": license_text,
            "language": language or "",
            "location": "",
            "event_date": "",
            "publication_date": "",
            "metadata_status": "unknown",
            "subtitles": "",
        }
    with open(manifest, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows.values())
    return {"manifest_rows": len(rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("title")
    parser.add_argument("source")
    parser.add_argument("license")
    parser.add_argument("--language", default=None)
    args = parser.parse_args()
    print(add(args.file, args.title, args.source, args.license, args.language))
