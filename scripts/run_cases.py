"""Exécute data/requetes/cas.csv hors serveur et produit le tableau obtenu."""

import argparse
import csv
from pathlib import Path

from psycopg.types.json import Json

from tracevideo.db import connect, migrate
from tracevideo.report import analyze

BASE = Path("data/requetes")


def submit(path, caption, subtitles):
    text = (BASE / subtitles).read_text(encoding="utf-8-sig") if subtitles else ""
    with connect() as db:
        query_id = db.execute(
            "INSERT INTO queries (filename, caption) VALUES (%s,%s) RETURNING id",
            (path.name, caption or None),
        ).fetchone()[0]
    report = analyze(path, caption, text, query_id)
    with connect() as db:
        db.execute(
            "UPDATE queries SET status=%s, report=%s WHERE id=%s",
            ("done", Json(report), query_id),
        )
    return report


def classify(report):
    if not report.get("found", False):
        return "not_found"
    types = sorted({a["type"] for a in report.get("anomalies", [])})
    return "found+" + (",".join(types) if types else "aucune_anomalie")


def verdict(expected, obtained):
    if expected == "not_found":
        return "OK" if obtained == "not_found" else "ECHEC"
    if expected == "non_testable":
        return "NON TESTABLE"
    if obtained == "not_found":
        return "ECHEC"
    if expected.startswith("anomaly:"):
        return "OK" if expected.split(":", 1)[1] in obtained else "ECHEC"
    if expected == "found_audio":
        return "OK" if "audio" in obtained or "aucune_anomalie" in obtained else "ECHEC"
    return "OK" if "aucune_anomalie" in obtained else "ECHEC"


def run(only=None):
    migrate()
    rows = []
    with open(BASE / "cas.csv", newline="", encoding="utf-8") as f:
        for case in csv.DictReader(f):
            label = case["file"] + (
                "/" + case["subtitles"] if case.get("subtitles") else ""
            )
            if only and only not in label:
                continue
            report = submit(
                BASE / case["file"], case.get("caption", ""), case.get("subtitles", "")
            )
            obtained = classify(report)
            rows.append(
                {
                    "cas": case["file"]
                    + ("/" + case["subtitles"] if case.get("subtitles") else ""),
                    "attendu": case["expected"],
                    "obtenu": obtained,
                    "verdict": verdict(case["expected"], obtained),
                }
            )
            print(rows[-1])
    with open(BASE / "resultats_cas.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, ["cas", "attendu", "obtenu", "verdict"])
        writer.writeheader()
        writer.writerows(rows)
    ok = sum(1 for r in rows if r["verdict"] == "OK")
    skipped = sum(1 for r in rows if r["verdict"] == "NON TESTABLE")
    return {
        "total": len(rows),
        "ok": ok,
        "echecs": len(rows) - ok - skipped,
        "non_testables": skipped,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default=None)
    args = parser.parse_args()
    print(run(args.only))
