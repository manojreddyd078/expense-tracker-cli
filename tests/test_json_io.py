import json

import pytest

from expense_tracker.database import initialize_schema, insert_expense, list_expenses
from expense_tracker.expense import Expense
from expense_tracker.json_io import JSON_FIELDS, export_json, import_json


def test_json_export_import_round_trip(tmp_path):
    source = tmp_path / "source.db"
    output = tmp_path / "expenses.json"
    initialize_schema(source)
    insert_expense(source, Expense("12.50", "food", "Lunch", "2026-12-03"))
    insert_expense(source, Expense("3.25", "transport", "Bus", "2026-12-04"))

    assert export_json(source, output) == 2
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload[0] == {"amount": "12.50", "category": "food", "description": "Lunch", "date": "2026-12-03"}

    target = tmp_path / "target.db"
    assert import_json(target, output) == 2
    assert [(item.amount_cents, item.category, item.date_iso) for item in list_expenses(target)] == [(1250, "food", "2026-12-03"), (325, "transport", "2026-12-04")]


@pytest.mark.parametrize(
    "payload",
    [
        "{not-json",
        {"amount": "1.00"},
        [{"amount": 1.0, "category": "food", "description": "x", "date": "2026-12-03"}],
        [{"amount": "0.00", "category": "food", "description": "x", "date": "2026-12-03"}],
    ],
)
def test_json_import_rejects_malformed_or_invalid_records(tmp_path, payload):
    path = tmp_path / "input.json"
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload), encoding="utf-8")
    database = tmp_path / "target.db"
    initialize_schema(database)

    with pytest.raises(ValueError):
        import_json(database, path)
    assert list_expenses(database) == []


def test_json_import_is_atomic_when_a_later_record_is_invalid(tmp_path):
    path = tmp_path / "input.json"
    path.write_text(
        json.dumps([
            {"amount": "1.00", "category": "food", "description": "valid", "date": "2026-12-03"},
            {"amount": "0.00", "category": "food", "description": "invalid", "date": "2026-12-03"},
        ]),
        encoding="utf-8",
    )
    database = tmp_path / "target.db"
    initialize_schema(database)

    with pytest.raises(ValueError):
        import_json(database, path)

    assert list_expenses(database) == []
