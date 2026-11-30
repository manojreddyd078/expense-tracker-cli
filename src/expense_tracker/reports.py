"""Read-only aggregate queries for expenses."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import sqlite3

from expense_tracker.database import _prepare_database_path


@dataclass(frozen=True)
class MonthlySummary:
    """Expense count and total integer cents for one calendar month."""

    year: int
    month: int
    count: int
    total_cents: int


def monthly_summary(path: str | Path, year: int, month: int) -> MonthlySummary:
    """Aggregate expenses within a calendar-safe half-open month interval."""
    try:
        start = date(year, month, 1)
        next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("year and month must define a valid calendar month") from None

    connection = sqlite3.connect(_prepare_database_path(path))
    try:
        row = connection.execute(
            "SELECT COUNT(*), COALESCE(SUM(amount_cents), 0) "
            "FROM expenses WHERE date >= ? AND date < ?",
            (start.isoformat(), next_month.isoformat()),
        ).fetchone()
    finally:
        connection.close()
    return MonthlySummary(year, month, int(row[0]), int(row[1]))
