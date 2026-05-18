"""Smoke tests for main FastAPI endpoints."""

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_overview_rent_roll_risks_diagnostics() -> None:
    assert client.get("/properties/canfield/overview").status_code == 200
    assert client.get("/properties/canfield/rent-roll").status_code == 200
    assert client.get("/properties/canfield/risks").status_code == 200
    assert client.get("/diagnostics").status_code == 200


def test_ingest_endpoint_can_be_monkeypatched(monkeypatch) -> None:
    from app import main

    monkeypatch.setattr(main, "run_ingestion", lambda: {"message": "Ingestion complete", "chunks_indexed": 32})
    response = client.post("/ingest")
    assert response.status_code == 200
    assert response.json()["message"] == "Ingestion complete"

