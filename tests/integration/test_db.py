from fastapi.testclient import TestClient

from tracevideo.api import app
from tracevideo.db import migrate

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_connection():
    migrate()
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"dimension": 2}


def test_stats_details():
    migrate()
    response = client.get("/api/stats/details")
    assert response.status_code == 200
    body = response.json()
    assert set(body) >= {"processing", "anomalies", "jobs", "quality"}


def test_stats_views():
    migrate()
    from tracevideo.db import connect

    with connect() as db:
        for view in (
            "stats_overview",
            "stats_processing",
            "stats_anomalies",
            "stats_jobs",
            "stats_quality",
        ):
            db.execute(f"SELECT * FROM {view}").fetchall()
