"""Tests for deterministic operating metrics."""

from app.services.metrics import (
    calculate_rent_upside,
    get_expiring_leases,
    get_occupancy,
    get_top_rent_upside_units,
)


def test_occupancy_calculation() -> None:
    result = get_occupancy("canfield")
    assert result["total_units"] >= 80
    assert 70 <= result["occupancy_rate"] <= 100


def test_rent_upside_calculation() -> None:
    result = calculate_rent_upside("brookline")
    assert result["monthly_rent_upside"] > 0
    assert result["vacant_renovated_market_rent"] >= 0


def test_top_rent_upside_units() -> None:
    rows = get_top_rent_upside_units("brookline", limit=5)
    assert len(rows) == 5
    assert rows[0]["monthly_upside"] >= rows[-1]["monthly_upside"]


def test_expiring_leases_calculation() -> None:
    harbor = get_expiring_leases("harbor", days=60)
    assert harbor["count"] >= 12
    assert all(row["property_id"] == "harbor" for row in harbor["leases"])

