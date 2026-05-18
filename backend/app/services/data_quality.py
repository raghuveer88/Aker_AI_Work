"""Deterministic data quality checks for structured property datasets.

These checks protect the AI layer from confidently summarizing bad inputs. The
risk engine uses the findings as one more source of operational risk.
"""

from __future__ import annotations

import pandas as pd


VALID_UNIT_STATUSES = {"occupied", "vacant", "notice", "make_ready"}


def analyze_rent_roll_quality(df: pd.DataFrame) -> list[dict]:
    """Return data-quality findings for the rent roll DataFrame.

    Inputs are the normalized rent_roll rows. The output is a list of risk-like
    dictionaries that can be shown in the UI and passed to the agent as evidence.
    """

    findings: list[dict] = []
    if df.empty:
        return findings

    duplicate_units = (
        df.dropna(subset=["property_id", "unit"])
        .groupby(["property_id", "unit"])
        .size()
        .reset_index(name="count")
    )
    duplicate_units = duplicate_units[duplicate_units["count"] > 1]
    if not duplicate_units.empty:
        findings.append(
            {
                "risk_type": "data_quality",
                "severity": "medium",
                "title": "Duplicate units detected",
                "evidence": f"{len(duplicate_units)} duplicate property/unit combinations were found.",
                "recommended_action": "Review rent roll export keys before using unit-level recommendations.",
                "affected_units": duplicate_units["unit"].head(10).tolist(),
            }
        )

    occupied_missing_lease = df[
        df["status"].isin(["occupied", "notice"]) & df["lease_end"].isna()
    ]
    if not occupied_missing_lease.empty:
        findings.append(
            {
                "risk_type": "data_quality",
                "severity": "medium",
                "title": "Occupied units missing lease end dates",
                "evidence": f"{len(occupied_missing_lease)} occupied/notice units are missing lease_end.",
                "recommended_action": "Fill lease end dates before renewal exposure decisions are finalized.",
                "affected_units": occupied_missing_lease["unit"].head(10).tolist(),
            }
        )

    negative_rents = df[(df["current_rent"] < 0) | (df["market_rent"] < 0)]
    if not negative_rents.empty:
        findings.append(
            {
                "risk_type": "data_quality",
                "severity": "high",
                "title": "Negative rent values detected",
                "evidence": f"{len(negative_rents)} rent roll rows contain negative current or market rent.",
                "recommended_action": "Correct rent values before calculating rent upside.",
                "affected_units": negative_rents["unit"].head(10).tolist(),
            }
        )

    market_far_below_current = df[(df["current_rent"] - df["market_rent"]) > 500]
    if not market_far_below_current.empty:
        findings.append(
            {
                "risk_type": "data_quality",
                "severity": "low",
                "title": "Market rent appears materially below current rent",
                "evidence": f"{len(market_far_below_current)} rows have market rent more than $500 below current rent.",
                "recommended_action": "Validate market rent import mapping and floorplan market-rent assumptions.",
                "affected_units": market_far_below_current["unit"].head(10).tolist(),
            }
        )

    missing_property_fields = df[df["property_id"].isna() | df["property_name"].isna()]
    if not missing_property_fields.empty:
        findings.append(
            {
                "risk_type": "data_quality",
                "severity": "high",
                "title": "Missing property identifiers",
                "evidence": f"{len(missing_property_fields)} rent roll rows are missing property_id or property_name.",
                "recommended_action": "Fix source-system property mapping before cross-property comparisons.",
                "affected_units": missing_property_fields["unit"].head(10).tolist(),
            }
        )

    invalid_statuses = df[~df["status"].isin(VALID_UNIT_STATUSES)]
    if not invalid_statuses.empty:
        findings.append(
            {
                "risk_type": "data_quality",
                "severity": "medium",
                "title": "Invalid unit status values",
                "evidence": f"{len(invalid_statuses)} rows use a status outside the accepted rent roll status list.",
                "recommended_action": "Normalize unit statuses to occupied, vacant, notice, or make_ready.",
                "affected_units": invalid_statuses["unit"].head(10).tolist(),
            }
        )

    return findings


def data_quality_score(findings: list[dict]) -> str:
    """Convert data-quality findings into a simple confidence signal. Based on how good the data is the recommendations confidence is determined."""

    if any(item["severity"] == "high" for item in findings):
        return "medium"
    if len(findings) >= 3:
        return "medium-high"
    return "high"

