"""Generate realistic synthetic multifamily operations data for the demo app."""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path


random.seed(42)
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = DATA / "ops_reports"
TODAY = date(2026, 5, 14)

PROPERTIES = [
    {"id": "canfield", "name": "Canfield Park", "units": 108, "buildings": ["A", "B", "C"]},
    {"id": "harbor", "name": "Harbor Ridge", "units": 96, "buildings": ["North", "South", "Marina"]},
    {"id": "brookline", "name": "Brookline Hall", "units": 118, "buildings": ["East", "West", "Central"]},
    {"id": "cedar", "name": "Cedar Run", "units": 112, "buildings": ["1", "2", "3", "4"]},
]
FLOORPLANS = ["studio", "1BR", "2BR", "3BR"]
BASE_RENTS = {"studio": 1425, "1BR": 1725, "2BR": 2180, "3BR": 2825}


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def unit_name(building: str, index: int) -> str:
    floor = (index % 4) + 1
    stack = (index % 24) + 1
    return f"{building}-{floor}{stack:02d}"


def build_rent_roll() -> list[dict]:
    rows: list[dict] = []
    for prop in PROPERTIES:
        for i in range(1, prop["units"] + 1):
            building = prop["buildings"][i % len(prop["buildings"])]
            floorplan = random.choices(FLOORPLANS, weights=[16, 39, 34, 11])[0]
            market = BASE_RENTS[floorplan] + random.randint(-85, 160)
            if prop["id"] == "brookline" and floorplan == "2BR":
                market += random.randint(130, 260)
            status = random.choices(
                ["occupied", "vacant", "notice", "make_ready"],
                weights=[78, 8, 9, 5],
            )[0]
            if prop["id"] == "canfield" and i <= 6:
                status = "make_ready" if i % 2 else "vacant"
            renovation_status = random.choices(
                ["classic", "partial", "renovated", "completed"],
                weights=[48, 20, 24, 8],
            )[0]
            if status in ["vacant", "make_ready"] and random.random() < 0.5:
                renovation_status = "renovated"
            discount = random.randint(0, 210)
            if prop["id"] == "brookline" and floorplan == "2BR":
                discount += random.randint(90, 230)
            current = market - discount if status in ["occupied", "notice"] else 0
            lease_start = TODAY - timedelta(days=random.randint(40, 360))
            lease_end = TODAY + timedelta(days=random.randint(15, 300))
            rows.append(
                {
                    "property_id": prop["id"],
                    "property_name": prop["name"],
                    "unit": unit_name(building, i),
                    "building": building,
                    "floorplan": floorplan,
                    "status": status,
                    "current_rent": current,
                    "market_rent": market,
                    "lease_start": lease_start.isoformat() if status in ["occupied", "notice"] else "",
                    "lease_end": lease_end.isoformat() if status in ["occupied", "notice"] else "",
                    "renovation_status": renovation_status,
                    "make_ready_status": random.choice(["not_applicable", "paint", "cleaning", "inspection"])
                    if status == "make_ready"
                    else "not_applicable",
                }
            )

    # A few intentional imperfections drive the data-quality risk cards.
    rows.append({**rows[20], "unit": rows[20]["unit"]})
    rows[45]["lease_end"] = ""
    rows[220]["market_rent"] = -100
    rows[330]["property_id"] = ""
    rows[331]["status"] = "unknown_status"
    return rows


def build_maintenance(rent_roll: list[dict]) -> list[dict]:
    rows: list[dict] = []
    categories = [
        "HVAC",
        "plumbing",
        "electrical",
        "appliance",
        "pest",
        "access",
        "common_area",
        "water_leak",
        "elevator",
        "landscaping",
    ]
    descriptions = {
        "HVAC": "Resident reports inconsistent cooling and elevated indoor temperature.",
        "water_leak": "Water staining observed near ceiling line; vendor follow-up requested.",
        "appliance": "Appliance service request affecting resident satisfaction.",
        "common_area": "Common area item noted during manager walk and resident feedback.",
        "plumbing": "Fixture backup or slow drain reported by resident.",
        "electrical": "Outlet or lighting issue requiring technician diagnosis.",
        "pest": "Resident requested pest control treatment.",
        "access": "Entry hardware or access control issue reported.",
        "elevator": "Elevator service inconsistency noted by residents.",
        "landscaping": "Exterior grounds item requires vendor attention.",
    }
    ticket = 1
    for prop in PROPERTIES:
        prop_units = [row for row in rent_roll if row.get("property_id") == prop["id"]]
        volume = {"canfield": 75, "harbor": 52, "brookline": 70, "cedar": 68}[prop["id"]]
        for _ in range(volume):
            unit = random.choice(prop_units)
            category = random.choice(categories)
            if prop["id"] == "brookline":
                category = random.choices(categories, weights=[8, 8, 6, 28, 6, 5, 25, 6, 3, 5])[0]
            if prop["id"] == "cedar":
                category = random.choices(categories, weights=[12, 14, 10, 18, 5, 7, 12, 12, 2, 8])[0]
            created = TODAY - timedelta(days=random.randint(0, 45))
            status = random.choices(["open", "in_progress", "closed"], weights=[34, 25, 41])[0]
            rows.append(
                {
                    "ticket_id": f"T-{ticket:04d}",
                    "property_id": prop["id"],
                    "property_name": prop["name"],
                    "unit": unit["unit"],
                    "building": unit["building"],
                    "category": category,
                    "priority": random.choices(["low", "medium", "high", "urgent"], weights=[35, 40, 20, 5])[0],
                    "status": status,
                    "created_date": created.isoformat(),
                    "description": descriptions[category],
                }
            )
            ticket += 1

    canfield_units = [r for r in rent_roll if r.get("property_id") == "canfield" and r["building"] == "B"]
    for category in ["HVAC", "water_leak", "HVAC", "water_leak", "HVAC", "HVAC", "water_leak", "HVAC"]:
        unit = random.choice(canfield_units)
        rows.append(
            {
                "ticket_id": f"T-{ticket:04d}",
                "property_id": "canfield",
                "property_name": "Canfield Park",
                "unit": unit["unit"],
                "building": "B",
                "category": category,
                "priority": random.choice(["high", "urgent"]),
                "status": random.choice(["open", "in_progress"]),
                "created_date": (TODAY - timedelta(days=random.randint(1, 10))).isoformat(),
                "description": "Clustered Building B issue with recurring HVAC performance and water intrusion concerns.",
            }
        )
        ticket += 1
    return rows


def build_renewals(rent_roll: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for prop in PROPERTIES:
        prop_units = [r for r in rent_roll if r.get("property_id") == prop["id"] and r["status"] in ["occupied", "notice"]]
        sample_size = min(len(prop_units), {"canfield": 38, "harbor": 52, "brookline": 42, "cedar": 36}[prop["id"]])
        for index, unit in enumerate(random.sample(prop_units, sample_size)):
            days = random.choice([random.randint(5, 30), random.randint(31, 60), random.randint(61, 90), random.randint(91, 180)])
            if prop["id"] == "harbor" and index < 24:
                days = random.randint(10, 58)
            probability = round(random.uniform(0.35, 0.92), 2)
            if prop["id"] == "harbor" and days <= 60:
                probability = round(random.uniform(0.18, 0.56), 2)
            rows.append(
                {
                    "property_id": prop["id"],
                    "property_name": prop["name"],
                    "unit": unit["unit"],
                    "lease_end": (TODAY + timedelta(days=days)).isoformat(),
                    "renewal_offer_sent": random.choice(["yes", "no"]),
                    "renewal_probability": probability,
                    "resident_status": random.choice(["current", "at_risk", "price_sensitive", "likely_to_renew"]),
                }
            )
    return rows


def build_renovations(rent_roll: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for prop in PROPERTIES:
        prop_units = [r for r in rent_roll if r.get("property_id") == prop["id"]]
        for unit in random.sample(prop_units, {"canfield": 26, "harbor": 20, "brookline": 34, "cedar": 32}[prop["id"]]):
            status = random.choices(["completed", "in_progress", "delayed", "planned"], weights=[38, 25, 15, 22])[0]
            if prop["id"] == "cedar":
                status = random.choices(["completed", "in_progress", "delayed", "planned"], weights=[18, 20, 42, 20])[0]
            lift = random.randint(120, 420)
            if prop["id"] == "brookline" and unit["floorplan"] == "2BR":
                lift += random.randint(120, 260)
            rows.append(
                {
                    "property_id": prop["id"],
                    "property_name": prop["name"],
                    "unit": unit["unit"],
                    "renovation_type": random.choice(["kitchen", "bath", "full interior", "flooring", "appliance package"]),
                    "status": status,
                    "expected_completion": (TODAY + timedelta(days=random.randint(-25, 75))).isoformat(),
                    "estimated_rent_lift": lift,
                }
            )
    return rows


def build_reports() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    report_details = {
        "canfield": {
            "buildings": ["B", "B", "A", "B", "C", "B", "B", "B"],
            "units": ["B-203", "B-317", "A-104", "B-221", "C-309", "B-118", "B-402", "B-214"],
            "issues": [
                "cooling calls after a compressor reset",
                "water staining near the north stair stack",
                "after-hours thermostat complaints",
                "repeat HVAC tickets tied to the same riser",
                "wet drywall follow-up after heavy rain",
                "vendor callback for uneven airflow",
                "resident concern about hallway humidity",
                "combined HVAC and water intrusion walkthrough",
            ],
            "actions": [
                "separate Building B water-intrusion tickets from routine HVAC work orders",
                "send a resident communication to affected B-stack homes",
                "schedule a vendor walkthrough for the B-200 and B-300 stacks",
                "audit repeat-ticket coding by building and category",
                "prioritize make-ready inspections away from affected Building B stacks",
                "request photos before closing water-related tickets",
                "review vendor notes with the maintenance supervisor",
                "prepare a Building B service plan for asset management",
            ],
        },
        "harbor": {
            "buildings": ["North", "South", "Marina", "North", "South", "Marina", "North", "South"],
            "units": ["North-214", "South-308", "Marina-112", "North-405", "South-221", "Marina-307", "North-118", "South-416"],
            "issues": [
                "renewal offers not yet acknowledged by price-sensitive residents",
                "lease expirations concentrated in the South building",
                "resident pushback on amenity-fee increases",
                "renewal calls delayed by incomplete contact preferences",
                "pricing objections from Marina-view residents",
                "several offers waiting on manager approval",
                "retention risk for residents comparing nearby concessions",
                "renewal exposure still elevated despite additional outreach",
            ],
            "actions": [
                "move the next 60-day expiration list into daily renewal standup",
                "send second-touch renewal emails to unresponsive residents",
                "review concession authority for residents below 50 percent probability",
                "prioritize phone outreach before sending final offer reminders",
                "prepare a pricing-pushback summary by floorplan",
                "confirm offer timing for all Marina and South building expirations",
                "separate true move-out risk from residents waiting on pricing approval",
                "brief leadership on retention risk and offer timing",
            ],
        },
        "brookline": {
            "buildings": ["East", "West", "Central", "East", "West", "Central", "East", "West"],
            "units": ["East-212", "West-318", "Central-405", "East-116", "West-224", "Central-311", "East-408", "West-119"],
            "issues": [
                "renovated 2BR prospects comparing premium finishes",
                "strong tour feedback on cabinet and appliance upgrades",
                "renewal pushback on larger renovated-rent increases",
                "pricing tests on two upgraded 2BR homes",
                "prospects asking for side-by-side classic versus renovated pricing",
                "leasing team seeing faster follow-up on renovated 2BR leads",
                "renewal residents requesting justification for higher upgrade premiums",
                "asset team asking for a renovated 2BR pricing summary",
            ],
            "actions": [
                "continue testing higher asking rents on renovated 2BR units",
                "prepare comparison sheets for classic and renovated 2BR tours",
                "track renewal objections separately from new-lease prospect feedback",
                "hold upgraded 2BR pricing unless tour-to-application conversion weakens",
                "send asset management a pricing readout for renovated homes",
                "prioritize photography for the newest upgraded 2BR unit",
                "coach leasing on explaining upgrade value to renewal residents",
                "summarize rent upside by floorplan before the next pricing call",
            ],
        },
        "cedar": {
            "buildings": ["1", "2", "3", "4", "2", "3", "1", "4"],
            "units": ["1-104", "2-219", "3-306", "4-118", "2-402", "3-211", "1-317", "4-405"],
            "issues": [
                "cabinet vendor rescheduling two make-ready turns",
                "flooring delivery delay holding back renovated availability",
                "appliance package mismatch found during final inspection",
                "unit status mismatch between renovation tracker and rent roll",
                "paint crew availability delaying Building 2 turns",
                "missing expected-completion date on one delayed scope",
                "make-ready queue growing behind vendor scheduling issues",
                "data cleanup needed before recommending next renovation sequence",
            ],
            "actions": [
                "confirm vendor dates before promising renovated availability",
                "resequence make-ready turns around flooring delivery",
                "reconcile renovation tracker status with rent roll availability",
                "escalate appliance substitutions before final inspection",
                "flag data-quality gaps for the regional manager",
                "move delayed units out of near-term leasing availability",
                "ask vendors for written recovery dates on delayed scopes",
                "prepare a clean turn-schedule file for operations review",
            ],
        },
    }

    for prop in PROPERTIES:
        for week in range(8):
            report_date = TODAY - timedelta(days=(7 - week) * 7)
            tours = random.randint(18, 46)
            apps = random.randint(5, 16)
            details = report_details[prop["id"]]
            building = details["buildings"][week]
            unit = details["units"][week]
            issue = details["issues"][week]
            action = details["actions"][week]
            prior_note = "This is the first report in the sample period."
            if week > 0:
                prior_note = (
                    f"Compared with the prior report, tours changed by {random.choice([-6, -4, -2, 3, 5, 7])} "
                    f"and applications changed by {random.choice([-3, -1, 1, 2, 4])}; the manager noted {issue}."
                )

            if prop["id"] == "canfield":
                leasing = (
                    f"Canfield recorded {tours} tours and {apps} applications. Prospects asked whether Building {building} "
                    f"service work near unit {unit} would affect move-in timing for nearby renovated homes."
                )
                resident = (
                    f"Residents in Building {building} reported {issue}. The manager is tracking repeat HVAC and water_leak "
                    f"tickets by building/category instead of treating them as isolated work orders."
                )
                maintenance = (
                    f"Maintenance focus is Building {building}, especially unit {unit} and adjacent stacks. Open items include "
                    "HVAC diagnostics, moisture checks, and resident follow-up after service completion."
                )
                renovation = (
                    "Renovated vacant units remain leaseable, but the team is avoiding promises on homes close to active "
                    "Building B service investigations until vendor notes are reviewed."
                )
                renewal = (
                    "Renewal exposure is secondary to resident communication; affected residents need clear timing, service "
                    "ownership, and confirmation that repeat tickets are being grouped correctly."
                )
            elif prop["id"] == "harbor":
                leasing = (
                    f"Harbor Ridge recorded {tours} tours and {apps} applications. Leasing remains steady, but unit {unit} "
                    f"in Building {building} highlighted pricing sensitivity during renewal outreach."
                )
                resident = (
                    f"Resident retention risk is concentrated in Building {building}. The team heard {issue}, which may affect "
                    "renewal probability for residents with expirations inside the next 60 days."
                )
                maintenance = (
                    "Maintenance volume remains normal and is not the main operating constraint; the larger risk is renewal "
                    "offer timing and whether pricing objections are resolved before notices increase."
                )
                renovation = (
                    "Renovation activity is limited and not a major driver in the latest available report; renewal conversion "
                    "and offer follow-up are more important for asset management."
                )
                renewal = (
                    f"The renewal team should focus on {unit} and similar upcoming expirations. Several residents need second "
                    "touches before final offer reminders are sent."
                )
            elif prop["id"] == "brookline":
                leasing = (
                    f"Brookline Hall recorded {tours} tours and {apps} applications. Renovated 2BR interest was strongest near "
                    f"{building} building unit {unit}, where prospects responded well to upgraded finishes."
                )
                resident = (
                    f"Resident feedback centered on {issue}. Existing residents understand the upgrades but want a clearer "
                    "explanation for higher renovated-rent renewal offers."
                )
                maintenance = (
                    "Maintenance comments were mostly appliance and common_area follow-ups, with no property-wide service "
                    "cluster competing with the renovated 2BR pricing opportunity."
                )
                renovation = (
                    f"Renovated 2BR homes near {unit} continue to support higher asking rents. The team is watching whether "
                    "tour-to-application conversion holds as pricing is tested."
                )
                renewal = (
                    "Renewal pushback is tied to upgraded-rent premiums, so leasing should separate new-prospect demand from "
                    "renewal affordability concerns."
                )
            else:
                leasing = (
                    f"Cedar Run recorded {tours} tours and {apps} applications. Leasing follow-up was constrained by unit {unit} "
                    f"in Building {building}, where availability depends on vendor completion timing."
                )
                resident = (
                    f"Resident and onsite feedback centered on {issue}. The team also found records where make_ready_status "
                    "did not match renovation status."
                )
                maintenance = (
                    "Maintenance items are renovation-adjacent: appliance punch work, flooring callbacks, and make-ready "
                    "inspection delays are affecting ready-date confidence."
                )
                renovation = (
                    f"Renovation sequencing remains the primary constraint. Building {building} needs confirmed vendor dates "
                    "before the unit is treated as available for leasing."
                )
                renewal = (
                    "Renewals are not the main risk, but data quality inconsistencies should be cleaned up before leadership "
                    "uses the tracker for recommendations."
                )

            text = f"""Property: {prop['name']}
Property ID: {prop['id']}
Report Date: {report_date.isoformat()}

Leasing traffic:
{leasing}

Resident feedback:
{resident}

Maintenance concerns:
{maintenance}

Renovation progress:
{renovation}

Renewal concerns:
{renewal}

Change since prior report:
{prior_note}

Manager notes:
For {prop['name']}, the onsite team recommends this next action: {action}.
"""
            filename = f"{prop['id']}_weekly_report_{report_date.strftime('%Y_%m_%d')}.txt"
            (REPORTS / filename).write_text(text, encoding="utf-8")


def main() -> None:
    rent_roll = build_rent_roll()
    write_csv(
        DATA / "rent_roll.csv",
        rent_roll,
        [
            "property_id",
            "property_name",
            "unit",
            "building",
            "floorplan",
            "status",
            "current_rent",
            "market_rent",
            "lease_start",
            "lease_end",
            "renovation_status",
            "make_ready_status",
        ],
    )
    write_csv(
        DATA / "maintenance_tickets.csv",
        build_maintenance(rent_roll),
        [
            "ticket_id",
            "property_id",
            "property_name",
            "unit",
            "building",
            "category",
            "priority",
            "status",
            "created_date",
            "description",
        ],
    )
    write_csv(
        DATA / "renewals.csv",
        build_renewals(rent_roll),
        [
            "property_id",
            "property_name",
            "unit",
            "lease_end",
            "renewal_offer_sent",
            "renewal_probability",
            "resident_status",
        ],
    )
    write_csv(
        DATA / "renovation_tracker.csv",
        build_renovations(rent_roll),
        [
            "property_id",
            "property_name",
            "unit",
            "renovation_type",
            "status",
            "expected_completion",
            "estimated_rent_lift",
        ],
    )
    build_reports()


if __name__ == "__main__":
    main()
