import csv
import subprocess

from tracevideo.index import index_pending
from tracevideo.ingest import ingest
from tracevideo.report import analyze


def make_video(path, source, tone):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", source,
         "-f", "lavfi", "-i", tone, "-t", "12", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip


def test_end_to_end(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sweep = "aevalsrc=0.4*sin(2*PI*(300+150*t)*t*(1+0.3*sin(3*t))):d=12"
    make_video(tmp_path / "a.mp4", "testsrc2=size=320x240:rate=10", sweep)
    make_video(tmp_path / "b.mp4", "mandelbrot=size=320x240:rate=10", "sine=300")
    (tmp_path / "bad.mp4").write_bytes(b"corrompu")
    with open(tmp_path / "m.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "license", "location", "publication_date"])
        writer.writerow(["a.mp4", "CC0", "Valence, Espagne", "2022-10-15"])
        writer.writerow(["b.mp4", "CC0", "", ""])
        writer.writerow(["bad.mp4", "CC0", "", ""])

    first = ingest(tmp_path / "m.csv")
    second = ingest(tmp_path / "m.csv")
    assert first["rejected"] == 1
    assert second["accepted"] == 0 and second["duplicates"] == 2
    assert index_pending()["failed"] == 0

    subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", "3", "-i", "a.mp4", "-t", "6", "q.mp4"],
        check=True,
    )
    report = analyze(tmp_path / "q.mp4", "Inondations à Casablanca en 2026")
    assert report["found"]
    assert report["source"]["location"] == "Valence, Espagne"
    assert {"chronology", "location"} <= {a["type"] for a in report["anomalies"]}
    assert abs(report["candidates"][0]["ref_start_ms"] - 3000) <= 2000
