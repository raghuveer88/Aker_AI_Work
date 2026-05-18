"""Date helpers used to keep tests and business calculations stable."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from app.config import settings


def project_today() -> date:
    """Return the fixed project date used for lease and ticket windows.

    The prototype uses a central date instead of date.today() so tests and demo
    screenshots remain stable even when the project is run months later.
    """

    return datetime.strptime(settings.project_date, "%Y-%m-%d").date()


def date_days_from_now(days: int) -> date:
    """Return a date offset from the fixed project date."""

    return project_today() + timedelta(days=days)

