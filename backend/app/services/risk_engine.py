"""Rule-based risk engine for multifamily operations.

The risk engine is deterministic on purpose. It turns structured operating data
into explainable risk cards before the LLM ever sees the context.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pandas as pd

from app.services.data_quality import analyze_rent_roll_quality
from app.services.metrics import _property_frame, _read_table, get_expiring_leases
from app.utils.dates import project_today


def detect_maintenance_cluster_risks(property_id: str) -> list[dict[str, Any]]:
    """Flag recent clusters of open or in-progress maintenance tickets."""

    df = _property_frame("maintenance_tickets", property_id)
    if df.empty:
        return []
    df["created_date"] = pd.to_datetime(df["created_date"], errors="coerce")
    recent_start = pd.Timestamp(project_today() - timedelta(days=14))
    active_recent = df[
        df["status"].isin(["open", "in_progress"]) & (df["created_date"] >= recent_start)
    ]
    grouped = (
        active_recent.groupby(["building", "category"])
        .agg(count=("ticket_id", "count"), units=("unit", lambda s: sorted(set(s.dropna()))))
        .reset_index()
    )
    risks: list[dict[str, Any]] = []
    for row in grouped[grouped["count"] >= 4].to_dict(orient="records"):
        severity = "high" if row["count"] >= 6 else "medium"
        risks.append(
            {
                "risk_type": "maintenance_cluster",
                "severity": severity,
                "title": f"{row['category'].replace('_', ' ').title()} cluster in Building {row['building']}",
                "evidence": f"{row['count']} open or in-progress {row['category']} tickets in Building {row['building']} in the last 14 days.",
                "recommended_action": "Schedule vendor inspection, inspect adjacent units, and send resident communication.",
                "affected_units": row["units"][:12],
                "affected_buildings": [row["building"]],
            }
        )
    return risks


def detect_renewal_exposure_risks(property_id: str) -> list[dict[str, Any]]:
    """Flag high renewal exposure with weak renewal probability."""

    expiring = get_expiring_leases(property_id, 60)["leases"]
    if not expiring:
        return []
    df = pd.DataFrame(expiring)
    df["renewal_probability"] = pd.to_numeric(df["renewal_probability"], errors="coerce").fillna(0)
    weak = df[df["renewal_probability"] < 0.5]
    if len(df) >= 12 and len(weak) >= 5:
        return [
            {
                "risk_type": "renewal_exposure",
                "severity": "high" if len(weak) >= 8 else "medium",
                "title": "Elevated renewal exposure in the next 60 days",
                "evidence": f"{len(df)} leases expire in 60 days and {len(weak)} have renewal probability below 50%.",
                "recommended_action": "Prioritize renewal outreach, segment concession strategy, and review pricing by floorplan.",
                "affected_units": weak["unit"].head(12).tolist(),
            }
        ]
    return []


def detect_rent_leakage_risks(property_id: str) -> list[dict[str, Any]]:
    """Flag units where current rent is materially below market rent."""

    df = _property_frame("rent_roll", property_id)
    if df.empty:
        return []
    df["current_rent"] = pd.to_numeric(df["current_rent"], errors="coerce").fillna(0)
    df["market_rent"] = pd.to_numeric(df["market_rent"], errors="coerce").fillna(0)
    df["monthly_upside"] = (df["market_rent"] - df["current_rent"]).clip(lower=0)
    leakage = df[df["status"].isin(["occupied", "notice"]) & (df["monthly_upside"] > 150)]
    if len(leakage) >= 8:
        return [
            {
                "risk_type": "rent_leakage",
                "severity": "medium" if len(leakage) < 20 else "high",
                "title": "Material rent leakage versus market rent",
                "evidence": f"{len(leakage)} occupied/notice units are more than $150 below market rent.",
                "recommended_action": "Review renewal pricing and prioritize high-upside units for pricing strategy.",
                "affected_units": leakage.sort_values("monthly_upside", ascending=False)["unit"]
                .head(12)
                .tolist(),
            }
        ]
    return []


def detect_renovation_delay_risks(property_id: str) -> list[dict[str, Any]]:
    """Flag delayed renovations or projects with missed expected completion dates."""

    df = _property_frame("renovation_tracker", property_id)
    if df.empty:
        return []
    df["expected_completion"] = pd.to_datetime(df["expected_completion"], errors="coerce")
    today = pd.Timestamp(project_today())
    delayed = df[(df["status"] == "delayed") | (df["expected_completion"] < today)]
    delayed = delayed[delayed["status"] != "completed"]
    if not delayed.empty:
        return [
            {
                "risk_type": "renovation_delay",
                "severity": "high" if len(delayed) >= 8 else "medium",
                "title": "Renovation delays may defer rent lift",
                "evidence": f"{len(delayed)} renovation items are delayed or past expected completion.",
                "recommended_action": "Escalate vendor blockers and resequence make-ready turns by leasing priority.",
                "affected_units": delayed["unit"].head(12).tolist(),
            }
        ]
    return []


def detect_data_quality_risks(property_id: str | None = None) -> list[dict[str, Any]]:
    """Run deterministic quality checks and optionally filter to one property."""

    df = _read_table("rent_roll")
    if property_id and not df.empty and "property_id" in df.columns:
        df = df[df["property_id"] == property_id].copy()
    return analyze_rent_roll_quality(df)


def get_risks(property_id: str) -> list[dict[str, Any]]:
    """Return all deterministic risk cards for a property."""

    risks: list[dict[str, Any]] = []
    risks.extend(detect_maintenance_cluster_risks(property_id))
    risks.extend(detect_renewal_exposure_risks(property_id))
    risks.extend(detect_rent_leakage_risks(property_id))
    risks.extend(detect_renovation_delay_risks(property_id))
    risks.extend(detect_data_quality_risks(property_id))
    severity_rank = {"high": 0, "medium": 1, "medium-high": 1, "low": 2}
    return sorted(risks, key=lambda item: severity_rank.get(item["severity"], 3))

