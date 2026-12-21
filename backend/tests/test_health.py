from unittest.mock import AsyncMock

import app.main as main_module
from app.core.config import settings
from app.worker import WorkerSettings
from fastapi.testclient import TestClient


def test_healthz_is_liveness_only() -> None:
    response = TestClient(main_module.app).get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "fleet-dispatch-api"}


def test_readyz_returns_200_when_dependencies_are_healthy(monkeypatch) -> None:
    monkeypatch.setattr(main_module, "check_db", AsyncMock(return_value=True))
    monkeypatch.setattr(main_module, "check_redis", AsyncMock(return_value=True))

    response = TestClient(main_module.app).get("/readyz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"database": "ok", "redis": "ok"},
    }


def test_readyz_returns_503_when_dependency_is_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(main_module, "check_db", AsyncMock(return_value=False))
    monkeypatch.setattr(main_module, "check_redis", AsyncMock(return_value=True))

    response = TestClient(main_module.app).get("/readyz")

    assert response.status_code == 503
    assert response.json() == {
        "status": "degraded",
        "checks": {"database": "unavailable", "redis": "ok"},
    }


def test_worker_reads_redis_settings_from_env_url() -> None:
    assert settings.redis_url.startswith("redis://")
    assert WorkerSettings.redis_settings.host
    assert WorkerSettings.redis_settings.port == 6379
