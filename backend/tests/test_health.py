from app.main import app
from fastapi.testclient import TestClient


def test_healthz_is_liveness_only() -> None:
    response = TestClient(app).get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "fleet-dispatch-api"}
