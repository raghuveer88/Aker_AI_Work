"""SQLAlchemy table definitions for the structured operating datasets.

The ingestion service loads CSVs into these tables. The deterministic analytics
services then query them to calculate occupancy, rent upside, renewals,
maintenance activity, renovation progress, and diagnostics.
"""

from __future__ import annotations

from sqlalchemy import Boolean, Date, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, engine


class RentRoll(Base):
    """Rent roll row for a single apartment unit."""

    __tablename__ = "rent_roll"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    property_id: Mapped[str | None] = mapped_column(String)
    property_name: Mapped[str | None] = mapped_column(String)
    unit: Mapped[str | None] = mapped_column(String)
    building: Mapped[str | None] = mapped_column(String)
    floorplan: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    current_rent: Mapped[float | None] = mapped_column(Float)
    market_rent: Mapped[float | None] = mapped_column(Float)
    lease_start: Mapped[Date | None] = mapped_column(Date)
    lease_end: Mapped[Date | None] = mapped_column(Date)
    renovation_status: Mapped[str | None] = mapped_column(String)
    make_ready_status: Mapped[str | None] = mapped_column(String)


class MaintenanceTicket(Base):
    """Maintenance ticket from the property operations workflow."""

    __tablename__ = "maintenance_tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(String, index=True)
    property_id: Mapped[str | None] = mapped_column(String)
    property_name: Mapped[str | None] = mapped_column(String)
    unit: Mapped[str | None] = mapped_column(String)
    building: Mapped[str | None] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
    priority: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    created_date: Mapped[Date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(String)


class Renewal(Base):
    """Lease renewal pipeline row."""

    __tablename__ = "renewals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    property_id: Mapped[str | None] = mapped_column(String)
    property_name: Mapped[str | None] = mapped_column(String)
    unit: Mapped[str | None] = mapped_column(String)
    lease_end: Mapped[Date | None] = mapped_column(Date)
    renewal_offer_sent: Mapped[bool | None] = mapped_column(Boolean)
    renewal_probability: Mapped[float | None] = mapped_column(Float)
    resident_status: Mapped[str | None] = mapped_column(String)


class Renovation(Base):
    """Renovation tracker row for upgrades and expected rent lifts."""

    __tablename__ = "renovation_tracker"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    property_id: Mapped[str | None] = mapped_column(String)
    property_name: Mapped[str | None] = mapped_column(String)
    unit: Mapped[str | None] = mapped_column(String)
    renovation_type: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    expected_completion: Mapped[Date | None] = mapped_column(Date)
    estimated_rent_lift: Mapped[float | None] = mapped_column(Float)


class IngestionMetadata(Base):
    """Small key/value table for diagnostics such as last ingestion time."""

    __tablename__ = "ingestion_metadata"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[str] = mapped_column(String)


def create_tables() -> None:
    """Create all SQLite tables declared in this module."""

    Base.metadata.create_all(bind=engine)

