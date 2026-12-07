import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.security import verify_api_key


def test_verify_api_key_allows_when_unset_and_rejects_mismatch(monkeypatch):
    monkeypatch.setattr(settings, "API_KEY", None)
    verify_api_key(None)

    monkeypatch.setattr(settings, "API_KEY", "secret-token")
    verify_api_key("secret-token")
    with pytest.raises(HTTPException) as exc:
        verify_api_key("wrong-token")
    assert exc.value.status_code == 401


def test_health_endpoint_returns_healthy():
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
