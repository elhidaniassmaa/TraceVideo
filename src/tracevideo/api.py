import os
import shutil
import uuid
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from psycopg.rows import dict_row
from psycopg.types.json import Json
from pydantic import BaseModel

load_dotenv()

app = FastAPI(
    title="TraceVideo API",
    description="Multimodal video retrieval and verification",
    version="0.1.0",
)

QUERY_DIR = Path("data/queries")
ALLOWED = {
    ".mp4", ".webm", ".mkv", ".mov", ".ogv",
    ".wav", ".mp3", ".ogg", ".m4a", ".flac",
    ".jpg", ".jpeg", ".png",
}  # fmt: skip
MAX_BYTES = 200 * 1024 * 1024


def connect(**kwargs):
    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
        connect_timeout=3,
        **kwargs,
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with connect() as db:
            sql = "SELECT vector_dims('[1,0]'::vector)"
            dimension = db.execute(sql).fetchone()[0]

    except (KeyError, psycopg.Error) as exc:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from exc

    return {"dimension": dimension}


def run_analysis(query_id, path, caption, subtitles):
    from tracevideo.report import analyze

    try:
        report, status = analyze(path, caption, subtitles, query_id), "done"
    except Exception as exc:  # noqa: BLE001 - l'erreur est conservée
        report, status = {"error": type(exc).__name__}, "failed"
        print(f"Analyse {query_id}: {exc}")
    with connect() as db:
        db.execute(
            "UPDATE queries SET status=%s, report=%s WHERE id=%s",
            (status, Json(report), query_id),
        )


@app.post("/api/analyses", status_code=202)
def create_analysis(
    file: UploadFile,
    tasks: BackgroundTasks,
    caption: str = Form(""),
    subtitles: str = Form(""),
):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(415, "Format non pris en charge")
    if file.size and file.size > MAX_BYTES:
        raise HTTPException(413, "Fichier trop volumineux")
    QUERY_DIR.mkdir(parents=True, exist_ok=True)
    path = QUERY_DIR / f"{uuid.uuid4().hex}{suffix}"
    with open(path, "wb") as out:
        shutil.copyfileobj(file.file, out)
    with connect() as db:
        query_id = db.execute(
            "INSERT INTO queries (filename, caption) VALUES (%s,%s) RETURNING id",
            (file.filename, caption),
        ).fetchone()[0]
    tasks.add_task(run_analysis, query_id, path, caption, subtitles)
    return {"id": query_id, "status": "pending"}


@app.get("/api/analyses")
def list_analyses():
    with connect(row_factory=dict_row) as db:
        return db.execute(
            "SELECT id, filename, status, created_at FROM queries "
            "ORDER BY id DESC LIMIT 50"
        ).fetchall()


@app.get("/api/analyses/{query_id}")
def get_analysis(query_id: int):
    with connect(row_factory=dict_row) as db:
        row = db.execute("SELECT * FROM queries WHERE id=%s", (query_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Analyse introuvable")
        row["reviews"] = db.execute(
            "SELECT decision, comment, created_at FROM reviews WHERE query_id=%s",
            (query_id,),
        ).fetchall()
    return row


class Review(BaseModel):
    decision: str
    comment: str = ""


@app.post("/api/analyses/{query_id}/review", status_code=201)
def review(query_id: int, body: Review):
    if body.decision not in {"confirmed", "rejected", "uncertain"}:
        raise HTTPException(422, "Décision invalide")
    try:
        with connect() as db:
            db.execute(
                "INSERT INTO reviews (query_id, decision, comment) VALUES (%s,%s,%s)",
                (query_id, body.decision, body.comment),
            )
    except psycopg.errors.ForeignKeyViolation as exc:
        raise HTTPException(404, "Analyse introuvable") from exc
    return {"saved": True}


@app.get("/api/videos")
def videos():
    with connect(row_factory=dict_row) as db:
        return db.execute(
            "SELECT v.id, v.title, v.language, v.location, v.event_date, "
            "v.processing_status, m.duration_ms FROM videos v "
            "JOIN media_files m ON m.video_id = v.id ORDER BY v.id"
        ).fetchall()


@app.get("/api/videos/{video_id}/file")
def video_file(video_id: int):
    with connect(row_factory=dict_row) as db:
        row = db.execute(
            "SELECT m.path FROM videos v "
            "JOIN media_files m ON m.video_id = v.id WHERE v.id=%s",
            (video_id,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Vidéo introuvable")
    path = Path(row["path"])
    if not path.is_file():
        raise HTTPException(404, "Fichier introuvable")
    return FileResponse(path, filename=path.name, content_disposition_type="inline")


@app.get("/api/stats")
def stats():
    with connect(row_factory=dict_row) as db:
        return db.execute("SELECT * FROM stats_overview").fetchone()


@app.get("/api/stats/details")
def stats_details():
    with connect(row_factory=dict_row) as db:
        return {
            "processing": db.execute("SELECT * FROM stats_processing").fetchall(),
            "anomalies": db.execute("SELECT * FROM stats_anomalies").fetchall(),
            "jobs": db.execute("SELECT * FROM stats_jobs").fetchall(),
            "quality": db.execute("SELECT * FROM stats_quality").fetchall(),
        }
