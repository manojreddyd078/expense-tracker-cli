"""CSV export and transactional import support."""

import csv
from pathlib import Path

from expense_tracker.database import database_connection, initialize_schema, list_expenses
from expense_tracker.expense import Expense
from expense_tracker.utils import format_cents


CSV_HEADERS = ("amount", "category", "description", "date")


def _insert_expenses_transactionally(database_path: str | Path, expenses: list[Expense]) -> int:
    """Insert prevalidated expenses in one transaction."""
    initialize_schema(database_path)
    with database_connection(database_path) as connection:
        try:
            connection.executemany(
                "INSERT INTO expenses (amount_cents, category, description, date) VALUES (?, ?, ?, ?)",
                [(item.amount_cents, item.category, item.description, item.date_iso) for item in expenses],
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
    return len(expenses)


def export_csv(database_path: str | Path, csv_path: str | Path) -> int:
    """Export expenses with a stable header and ISO dates."""
    destination = Path(csv_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    expenses = list_expenses(database_path)
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_HEADERS)
        writer.writeheader()
        for expense in expenses:
            writer.writerow(
                {
                    "amount": format_cents(expense.amount_cents)[1:],
                    "category": expense.category,
                    "description": expense.description,
                    "date": expense.date_iso,
                }
            )
    return len(expenses)


def import_csv(database_path: str | Path, csv_path: str | Path) -> int:
    """Validate every CSV row, then insert all rows in one transaction."""
    source = Path(csv_path)
    with source.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != CSV_HEADERS:
            raise ValueError(f"CSV header must be: {','.join(CSV_HEADERS)}")
        expenses = []
        for row_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"row {row_number} has missing columns")
            try:
                expenses.append(Expense(row["amount"], row["category"], row["description"], row["date"]))
            except (ValueError, TypeError) as error:
                raise ValueError(f"row {row_number}: {error}") from error

    return _insert_expenses_transactionally(database_path, expenses)
