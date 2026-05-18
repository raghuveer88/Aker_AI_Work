"""Tests for rent roll data-quality checks."""

import pandas as pd

from app.services.data_quality import analyze_rent_roll_quality, data_quality_score


def test_data_quality_findings() -> None:
    df = pd.DataFrame(
        [
            {
                "property_id": "x",
                "property_name": "Test",
                "unit": "101",
                "status": "occupied",
                "lease_end": None,
                "current_rent": 1200,
                "market_rent": 1000,
            },
            {
                "property_id": "x",
                "property_name": "Test",
                "unit": "101",
                "status": "occupied",
                "lease_end": "2026-06-01",
                "current_rent": -50,
                "market_rent": 1300,
            },
        ]
    )
    findings = analyze_rent_roll_quality(df)
    assert len(findings) >= 3
    assert data_quality_score(findings) in {"medium", "medium-high"}

