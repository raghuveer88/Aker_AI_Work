"""Deterministic operating metrics for multifamily properties.

This file is intentionally boring in the best possible way: all business-
critical numbers are calculated with Pandas from SQLite tables. The LLM never
gets to invent occupancy, rent upside, expiring leases, or ticket counts.
"""

from __future__ import annotations

import sqlite3
from datetime import timedelta
from typing import Any

import pandas as pd

from app.db import sqlite_connect
from app.utils.dates import project_today


def _read_table(table: str) -> pd.DataFrame:
    """Read a SQLite table into a DataFrame.

    The input is a trusted internal table name. The return value is a DataFrame
    used by deterministic metric functions.
    """

    try:
        with sqlite_connect() as conn:
            return pd.read_sql_query(f"SELECT * FROM {table}", conn)
    except (sqlite3.OperationalError, FileNotFoundError):
        return pd.DataFrame()


def _property_frame(table: str, property_id: str) -> pd.DataFrame:
    """Return rows for one property from a structured table."""

    df = _read_table(table)
    if df.empty or "property_id" not in df.columns:
        return df
    return df[df["property_id"] == property_id].copy()


def get_properties() -> list[dict[str, str]]:
    """Return available properties from the rent roll."""

    df = _read_table("rent_roll")
    if df.empty:
        return []
    properties = (
        df.dropna(subset=["property_id", "property_name"])
        [["property_id", "property_name"]]
        .drop_duplicates()
        .sort_values("property_name")
    )
    return properties.to_dict(orient="records")


def get_occupancy(property_id: str) -> dict[str, Any]:
    """Calculate occupancy for a property.

    Occupied and notice units count as occupied. Vacant and make_ready units do
    not. This metric is deterministic because occupancy is board/investor-grade
    information and should not be delegated to an LLM.
    """

    df = _property_frame("rent_roll", property_id)
    if df.empty:
        return {"occupied_units": 0, "total_units": 0, "occupancy_rate": 0.0}
    rentable = df[df["status"].isin(["occupied", "notice", "vacant", "make_ready"])]
    occupied = rentable[rentable["status"].isin(["occupied", "notice"])]
    total = int(len(rentable))
    rate = round((len(occupied) / total) * 100, 1) if total else 0.0
    return {"occupied_units": int(len(occupied)), "total_units": total, "occupancy_rate": rate}


def get_vacant_units(property_id: str) -> int:
    """Return the count of vacant units for one property."""

    df = _property_frame("rent_roll", property_id)
    return int((df["status"] == "vacant").sum()) if not df.empty else 0


def get_make_ready_units(property_id: str) -> int:
    """Return the count of make-ready units for one property."""

    df = _property_frame("rent_roll", property_id)
    return int((df["status"] == "make_ready").sum()) if not df.empty else 0


def get_expiring_leases(property_id: str, days: int = 60) -> dict[str, Any]:
    """Return leases expiring within a fixed forward-looking window."""

    df = _property_frame("renewals", property_id)
    if df.empty:
        return {"count": 0, "leases": []}
    df["lease_end"] = pd.to_datetime(df["lease_end"], errors="coerce")
    start = pd.Timestamp(project_today())
    end = pd.Timestamp(project_today() + timedelta(days=days))
    expiring = df[(df["lease_end"] >= start) & (df["lease_end"] <= end)].copy()
    expiring = expiring.sort_values(["lease_end", "renewal_probability"])
    return {"count": int(len(expiring)), "leases": expiring.to_dict(orient="records")}


def calculate_rent_upside(property_id: str) -> dict[str, Any]:
    """Calculate monthly rent upside for occupied and notice units.

    Rent upside is max(market_rent - current_rent, 0). Vacant renovated unit
    market rent is reported separately so the user can distinguish renewal/rent
    leakage from leasing potential.
    """

    df = _property_frame("rent_roll", property_id)
    if df.empty:
        return {"monthly_rent_upside": 0.0, "vacant_renovated_market_rent": 0.0}
    df["current_rent"] = pd.to_numeric(df["current_rent"], errors="coerce").fillna(0)
    df["market_rent"] = pd.to_numeric(df["market_rent"], errors="coerce").fillna(0)
    df["monthly_upside"] = (df["market_rent"] - df["current_rent"]).clip(lower=0)
    occupied = df[df["status"].isin(["occupied", "notice"])]
    vacant_renovated = df[
        (df["status"].isin(["vacant", "make_ready"]))
        & (df["renovation_status"].isin(["renovated", "completed"]))
    ]
    return {
        "monthly_rent_upside": round(float(occupied["monthly_upside"].sum()), 2),
        "vacant_renovated_market_rent": round(float(vacant_renovated["market_rent"].sum()), 2),
    }


def get_top_rent_upside_units(property_id: str, limit: int = 10) -> list[dict[str, Any]]:
    """Return the unit rows with the largest monthly rent upside."""

    df = _property_frame("rent_roll", property_id)
    if df.empty:
        return []
    df["current_rent"] = pd.to_numeric(df["current_rent"], errors="coerce").fillna(0)
    df["market_rent"] = pd.to_numeric(df["market_rent"], errors="coerce").fillna(0)
    df["monthly_upside"] = (df["market_rent"] - df["current_rent"]).clip(lower=0)
    cols = [
        "unit",
        "building",
        "floorplan",
        "status",
        "current_rent",
        "market_rent",
        "monthly_upside",
        "lease_end",
        "renovation_status",
        "make_ready_status",
    ]
    return df[df["status"].isin(["occupied", "notice"])].sort_values(
        "monthly_upside", ascending=False
    )[cols].head(limit).to_dict(orient="records")


def get_rent_roll(property_id: str) -> list[dict[str, Any]]:
    """Return unit-level rent roll rows with calculated monthly upside."""

    df = _property_frame("rent_roll", property_id)
    if df.empty:
        return []
    df["current_rent"] = pd.to_numeric(df["current_rent"], errors="coerce").fillna(0)
    df["market_rent"] = pd.to_numeric(df["market_rent"], errors="coerce").fillna(0)
    df["monthly_upside"] = (df["market_rent"] - df["current_rent"]).clip(lower=0)
    cols = [
        "unit",
        "building",
        "floorplan",
        "status",
        "current_rent",
        "market_rent",
        "monthly_upside",
        "lease_end",
        "renovation_status",
        "make_ready_status",
    ]
    return df[cols].sort_values(["building", "unit"]).to_dict(orient="records")


def get_maintenance_summary(property_id: str) -> dict[str, Any]:
    """Return deterministic maintenance counts by status, category, and priority."""

    df = _property_frame("maintenance_tickets", property_id)
    if df.empty:
        return {"open_tickets": 0, "high_risk_tickets": 0, "by_category": {}, "by_building": {}}
    active = df[df["status"].isin(["open", "in_progress"])]
    high_risk = active[active["priority"].isin(["high", "urgent"])]
    return {
        "open_tickets": int(len(active)),
        "high_risk_tickets": int(len(high_risk)),
        "by_category": active.groupby("category").size().sort_values(ascending=False).to_dict(),
        "by_building": active.groupby("building").size().sort_values(ascending=False).to_dict(),
    }


def get_renovation_summary(property_id: str) -> dict[str, Any]:
    """Return renovation counts and expected rent lift by status."""

    df = _property_frame("renovation_tracker", property_id)
    if df.empty:
        return {"total_projects": 0, "by_status": {}, "estimated_rent_lift": 0}
    df["estimated_rent_lift"] = pd.to_numeric(df["estimated_rent_lift"], errors="coerce").fillna(0)
    return {
        "total_projects": int(len(df)),
        "by_status": df.groupby("status").size().to_dict(),
        "estimated_rent_lift": round(float(df["estimated_rent_lift"].sum()), 2),
    }


def get_property_overview_metrics(property_id: str) -> dict[str, Any]:
    """Return the metric card payload for the overview dashboard."""

    occupancy = get_occupancy(property_id)
    upside = calculate_rent_upside(property_id)
    maintenance = get_maintenance_summary(property_id)
    expiring = get_expiring_leases(property_id, 60)
    risk_level = "low"
    if maintenance["high_risk_tickets"] >= 6 or expiring["count"] >= 18:
        risk_level = "medium-high"
    elif maintenance["high_risk_tickets"] >= 3 or expiring["count"] >= 10:
        risk_level = "medium"
    return {
        "occupancy_rate": occupancy["occupancy_rate"],
        "vacant_units": get_vacant_units(property_id),
        "make_ready_units": get_make_ready_units(property_id),
        "leases_expiring_60d": expiring["count"],
        "monthly_rent_upside": upside["monthly_rent_upside"],
        "open_maintenance_tickets": maintenance["open_tickets"],
        "high_risk_tickets": maintenance["high_risk_tickets"],
        "overall_risk_level": risk_level,
    }

