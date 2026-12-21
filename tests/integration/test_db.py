from fastapi.testclient import TestClient

from tracevideo.api import app

client = TestClient(app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_connection():
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"dimension": 2}
