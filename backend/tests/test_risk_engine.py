"""Tests for deterministic risk rules."""

from app.services.risk_engine import get_risks


def test_maintenance_cluster_detection() -> None:
    risks = get_risks("canfield")
    assert any(risk["risk_type"] == "maintenance_cluster" for risk in risks)


def test_renewal_exposure_detection() -> None:
    risks = get_risks("harbor")
    assert any(risk["risk_type"] == "renewal_exposure" for risk in risks)


def test_renovation_delay_detection() -> None:
    risks = get_risks("cedar")
    assert any(risk["risk_type"] == "renovation_delay" for risk in risks)


def test_rent_leakage_detection() -> None:
    risks = get_risks("brookline")
    assert any(risk["risk_type"] == "rent_leakage" for risk in risks)


def test_data_quality_detection() -> None:
    risks = get_risks("cedar")
    assert any(risk["risk_type"] == "data_quality" for risk in risks)

