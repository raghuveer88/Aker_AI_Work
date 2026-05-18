"""API tests for non-AI behavior and controlled OpenAI configuration errors."""

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_works() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_properties_work_without_openai_key() -> None:
    response = client.get("/properties")
    assert response.status_code == 200
    assert len(response.json()) == 4


def test_missing_openai_key_returns_clear_error(monkeypatch) -> None:
    from app.config import settings

    monkeypatch.setattr(settings, "openai_api_key", None, raising=False)
    response = client.post(
        "/chat",
        json={"property_id": "canfield", "question": "What is the latest status?"},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "OPENAI_API_KEY is not configured. Please set it in your environment."
