from expense_tracker.database import initialize_schema, insert_expense
from expense_tracker.expense import Expense
from expense_tracker.reports import monthly_summary
import pytest


def test_monthly_summary_counts_and_totals_exact_cents(tmp_path):
    path = tmp_path / "summary.db"
    initialize_schema(path)
    insert_expense(path, Expense("10.01", "food", "A", "2026-01-15"))
    insert_expense(path, Expense("2.99", "food", "B", "2026-01-31"))
    insert_expense(path, Expense("7.00", "food", "C", "2026-02-01"))

    result = monthly_summary(path, 2026, 1)

    assert (result.count, result.total_cents) == (2, 1300)


def test_monthly_summary_handles_empty_month(tmp_path):
    path = tmp_path / "summary.db"
    initialize_schema(path)

    result = monthly_summary(path, 2026, 3)

    assert (result.count, result.total_cents) == (0, 0)


def test_monthly_summary_respects_year_boundary(tmp_path):
    path = tmp_path / "summary.db"
    initialize_schema(path)
    insert_expense(path, Expense("1.00", "food", "December", "2025-12-31"))
    insert_expense(path, Expense("2.00", "food", "January", "2026-01-01"))

    assert monthly_summary(path, 2025, 12).total_cents == 100
    assert monthly_summary(path, 2026, 1).total_cents == 200


@pytest.mark.parametrize("year, month", [(2026, 0), (2026, 13), (2026, -1)])
def test_monthly_summary_rejects_invalid_month(year, month, tmp_path):
    with pytest.raises(ValueError):
        monthly_summary(tmp_path / "summary.db", year, month)
