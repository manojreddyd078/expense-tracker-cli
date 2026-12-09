"""Read-only aggregate queries for expenses."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

from expense_tracker.database import database_connection


@dataclass(frozen=True)
class MonthlySummary:
    """Expense count and total integer cents for one calendar month."""

    year: int
    month: int
    count: int
    total_cents: int


@dataclass(frozen=True)
class CategorySummary:
    """One category's share of a selected month's expenses."""

    category: str
    total_cents: int
    percentage: Decimal


def _month_bounds(year: int, month: int) -> tuple[str, str]:
    """Return the ISO date interval for a valid calendar month."""
    try:
        start = date(year, month, 1)
        next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("year and month must define a valid calendar month") from None
    return start.isoformat(), next_month.isoformat()


def monthly_summary(path: str | Path, year: int, month: int) -> MonthlySummary:
    """Aggregate expenses within a calendar-safe half-open month interval."""
    start, end = _month_bounds(year, month)

    with database_connection(path) as connection:
        row = connection.execute(
            "SELECT COUNT(*), COALESCE(SUM(amount_cents), 0) "
            "FROM expenses WHERE date >= ? AND date < ?",
            (start, end),
        ).fetchone()
    return MonthlySummary(year, month, int(row[0]), int(row[1]))


def category_breakdown(path: str | Path, year: int, month: int) -> list[CategorySummary]:
    """Return category totals and rounded percentages for one calendar month."""
    start, end = _month_bounds(year, month)
    with database_connection(path) as connection:
        rows = connection.execute(
            "SELECT category, SUM(amount_cents) FROM expenses "
            "WHERE date >= ? AND date < ? GROUP BY category ORDER BY category ASC",
            (start, end),
        ).fetchall()
    total_cents = sum(int(cents) for _, cents in rows)
    if total_cents == 0:
        return []
    total = Decimal(total_cents)
    return [
        CategorySummary(
            category=str(category),
            total_cents=int(cents),
            percentage=(Decimal(cents) * 100 / total).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            ),
        )
        for category, cents in rows
    ]
