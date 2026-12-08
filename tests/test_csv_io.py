import csv

import pytest

from expense_tracker.csv_io import CSV_HEADERS, export_csv, import_csv
from expense_tracker.database import initialize_schema, list_expenses
from expense_tracker.expense import Expense
from expense_tracker.database import insert_expense


def test_csv_export_has_stable_header_and_round_trips(tmp_path):
    database_path = tmp_path / "source.db"
    csv_path = tmp_path / "expenses.csv"
    initialize_schema(database_path)
    insert_expense(database_path, Expense("12.50", "food", "Lunch, team", "2026-12-01"))

    assert export_csv(database_path, csv_path) == 1
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert tuple(rows[0]) == CSV_HEADERS
    assert rows[1] == ["12.50", "food", "Lunch, team", "2026-12-01"]

    target = tmp_path / "target.db"
    assert import_csv(target, csv_path) == 1
    imported = list_expenses(target)
    assert [(item.amount_cents, item.category, item.description, item.date_iso) for item in imported] == [(1250, "food", "Lunch, team", "2026-12-01")]


@pytest.mark.parametrize(
    "content",
    [
        "amount,category,wrong,date\n1.00,food,x,2026-12-01\n",
        "amount,category,description,date\nnot-money,food,x,2026-12-01\n",
        "amount,category,description,date\n1.00,unknown,x,2026-12-01\n",
        "amount,category,description,date\n1.00,food,x,not-a-date\n",
    ],
)
def test_csv_import_rejects_bad_input_without_partial_changes(tmp_path, content):
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text(content, encoding="utf-8")
    database_path = tmp_path / "target.db"
    initialize_schema(database_path)

    with pytest.raises(ValueError):
        import_csv(database_path, csv_path)

    assert list_expenses(database_path) == []


def test_csv_import_rejects_extra_columns_without_writing(tmp_path):
    path = tmp_path / "extra.csv"
    path.write_text(
        "amount,category,description,date\n1.00,food,ok,2026-12-01,unexpected\n",
        encoding="utf-8",
    )
    database = tmp_path / "target.db"
    initialize_schema(database)

    with pytest.raises(ValueError):
        import_csv(database, path)
    assert list_expenses(database) == []


def test_csv_import_is_atomic_when_a_later_record_is_invalid(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text(
        "amount,category,description,date\n"
        "1.00,food,valid,2026-12-03\n"
        "0.00,food,invalid,2026-12-03\n",
        encoding="utf-8",
    )
    database = tmp_path / "target.db"
    initialize_schema(database)

    with pytest.raises(ValueError):
        import_csv(database, path)

    assert list_expenses(database) == []
