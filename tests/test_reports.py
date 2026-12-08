from expense_tracker.database import initialize_schema, insert_expense
from expense_tracker.expense import Expense
from expense_tracker.reports import category_breakdown, monthly_summary
from decimal import Decimal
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


def test_category_breakdown_totals_percentages_and_reconciliation(tmp_path):
    path = tmp_path / "summary.db"
    initialize_schema(path)
    insert_expense(path, Expense("1.00", "food", "A", "2026-04-10"))
    insert_expense(path, Expense("2.00", "food", "B", "2026-04-11"))
    insert_expense(path, Expense("1.00", "transport", "C", "2026-04-12"))

    rows = category_breakdown(path, 2026, 4)

    assert [(row.category, row.total_cents) for row in rows] == [("food", 300), ("transport", 100)]
    assert [row.percentage for row in rows] == [Decimal("75.00"), Decimal("25.00")]
    assert sum(row.total_cents for row in rows) == monthly_summary(path, 2026, 4).total_cents


def test_category_breakdown_rounds_with_decimal_and_empty_month(tmp_path):
    path = tmp_path / "summary.db"
    initialize_schema(path)
    for category in ("food", "transport", "housing"):
        insert_expense(path, Expense("1.00", category, category, "2026-05-01"))

    rows = category_breakdown(path, 2026, 5)

    assert [row.percentage for row in rows] == [Decimal("33.33")] * 3
    assert category_breakdown(path, 2026, 6) == []


def test_category_breakdown_uses_exact_month_boundaries(tmp_path):
    path = tmp_path / "summary.db"
    initialize_schema(path)
    insert_expense(path, Expense("1.00", "food", "Previous", "2026-01-31"))
    insert_expense(path, Expense("2.00", "food", "First", "2026-02-01"))
    insert_expense(path, Expense("3.00", "food", "Last", "2026-02-28"))
    insert_expense(path, Expense("4.00", "food", "Next", "2026-03-01"))

    result = monthly_summary(path, 2026, 2)

    assert (result.count, result.total_cents) == (2, 500)
