"""Fusionne data/metadata/wikimedia.csv dans manifest_wm.csv sans doublons."""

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
META = Path("data/metadata")


def merge():
    META.mkdir(parents=True, exist_ok=True)
    target = META / "manifest_wm.csv"
    known = {}
    if target.is_file():
        with open(target, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                known[row["file"]] = row
    fresh = META / "wikimedia.csv"
    added = 0
    if fresh.is_file():
        with open(fresh, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                key = row.get("file") or row.get("title")
                if key and key not in known:
                    known[key] = row
                    added += 1
    with open(target, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(known.values())
    return {"manifest_rows": len(known), "added": added}


if __name__ == "__main__":
    print(merge())
