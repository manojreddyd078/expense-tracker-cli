"""JSON export and transactional import support."""

import json
from pathlib import Path

from expense_tracker.csv_io import _insert_expenses_transactionally
from expense_tracker.database import list_expenses
from expense_tracker.expense import Expense
from expense_tracker.utils import format_cents


JSON_FIELDS = ("amount", "category", "description", "date")


def export_json(database_path: str | Path, json_path: str | Path) -> int:
    """Export a JSON list of records with stable fields and ISO dates."""
    destination = Path(json_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    records = [
        {
            "amount": format_cents(expense.amount_cents)[1:],
            "category": expense.category,
            "description": expense.description,
            "date": expense.date_iso,
        }
        for expense in list_expenses(database_path)
    ]
    destination.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    return len(records)


def import_json(database_path: str | Path, json_path: str | Path) -> int:
    """Validate a JSON list of records before one transactional database import."""
    try:
        payload = json.loads(Path(json_path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON: {error.msg}") from error
    if not isinstance(payload, list):
        raise ValueError("JSON root must be a list of records")

    expenses = []
    for index, record in enumerate(payload, start=1):
        if not isinstance(record, dict) or set(record) != set(JSON_FIELDS):
            raise ValueError(f"record {index} must contain exactly: {', '.join(JSON_FIELDS)}")
        if any(not isinstance(record[field], str) for field in JSON_FIELDS):
            raise ValueError(f"record {index} fields must all be strings")
        try:
            expenses.append(Expense(record["amount"], record["category"], record["description"], record["date"]))
        except (ValueError, TypeError) as error:
            raise ValueError(f"record {index}: {error}") from error
    return _insert_expenses_transactionally(database_path, expenses)
