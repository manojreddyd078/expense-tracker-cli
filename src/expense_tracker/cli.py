"""Command-line interface for the expense tracker."""

import argparse
import csv
import os
from pathlib import Path
import sqlite3
import sys

from expense_tracker.database import (
    delete_expense,
    get_expense,
    initialize_schema,
    insert_expense,
    list_expenses,
    update_expense,
)
from expense_tracker.categories import SUPPORTED_CATEGORIES
from expense_tracker.csv_io import export_csv, import_csv
from expense_tracker.json_io import export_json, import_json
from expense_tracker.expense import Expense
from expense_tracker.reports import category_breakdown, monthly_summary
from expense_tracker.utils import format_cents

DB_ENV_VAR = "EXPENSE_TRACKER_DB"
DEFAULT_DB_PATH = Path.cwd() / "data" / "expenses.db"


def positive_id(value: str) -> int:
    """Parse a strictly positive expense ID for CLI commands."""
    try:
        parsed = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("ID must be a positive integer") from None
    if parsed <= 0:
        raise argparse.ArgumentTypeError("ID must be a positive integer")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="expense-tracker")
    parser.add_argument("--db", type=Path, help=f"Database path (overrides ${DB_ENV_VAR}).")
    commands = parser.add_subparsers(dest="command")
    add = commands.add_parser("add", help="Add an expense")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("date")
    add.add_argument("--description", default="")
    listing = commands.add_parser("list", help="List expenses")
    listing.add_argument("--category")
    listing.add_argument("--start-date")
    listing.add_argument("--end-date")
    show = commands.add_parser("show", help="Show one expense")
    show.add_argument("id", type=positive_id)
    update = commands.add_parser("update", help="Update an expense")
    update.add_argument("id", type=positive_id)
    update.add_argument("--amount")
    update.add_argument("--category")
    update.add_argument("--description")
    update.add_argument("--date")
    delete = commands.add_parser("delete", help="Delete an expense")
    delete.add_argument("id", type=positive_id)
    commands.add_parser("categories", help="List supported categories")
    summary = commands.add_parser("summary", help="Summarize one calendar month")
    summary.add_argument("year", type=int)
    summary.add_argument("month", type=int)
    breakdown = commands.add_parser("breakdown", help="Show category totals for one month")
    breakdown.add_argument("year", type=int)
    breakdown.add_argument("month", type=int)
    export = commands.add_parser("export", help="Export expenses to CSV")
    export.add_argument("file", type=Path)
    export.add_argument("--format", choices=("csv", "json"), required=True)
    import_command = commands.add_parser("import", help="Import expenses from CSV")
    import_command.add_argument("file", type=Path)
    import_command.add_argument("--format", choices=("csv", "json"), required=True)
    return parser


def resolve_db_path(cli_path: Path | None = None) -> Path:
    if cli_path is not None:
        return cli_path
    env_path = os.environ.get(DB_ENV_VAR)
    return Path(env_path) if env_path else DEFAULT_DB_PATH


def _display(expense: Expense) -> None:
    print(f"#{expense.id}: {expense.amount_formatted} | {expense.category} | {expense.date_iso} | {expense.description}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.error("the following arguments are required: command")
    if args.command == "categories":
        print("Supported categories:")
        for category in SUPPORTED_CATEGORIES:
            print(f"- {category}")
        return 0
    database_path = resolve_db_path(args.db)
    try:
        initialize_schema(database_path)
        if args.command == "add":
            expense_id = insert_expense(database_path, Expense(args.amount, args.category, args.description, args.date))
            print(f"Added expense #{expense_id}.")
        elif args.command == "list":
            for expense in list_expenses(
                database_path,
                category=args.category,
                start_date=args.start_date,
                end_date=args.end_date,
            ):
                _display(expense)
        elif args.command == "show":
            expense = get_expense(database_path, args.id)
            if expense is None:
                print(f"Expense #{args.id} not found.", file=sys.stderr)
                return 1
            _display(expense)
        elif args.command == "update":
            changed = update_expense(database_path, args.id, amount=args.amount, category=args.category, description=args.description, date=args.date)
            if not changed:
                print(f"Expense #{args.id} not found.", file=sys.stderr)
                return 1
            print(f"Updated expense #{args.id}.")
        elif args.command == "delete":
            deleted = delete_expense(database_path, args.id)
            if not deleted:
                print(f"Expense #{args.id} not found.", file=sys.stderr)
                return 1
            print(f"Deleted expense #{args.id}.")
        elif args.command == "summary":
            result = monthly_summary(database_path, args.year, args.month)
            print(
                f"Summary for {result.year:04d}-{result.month:02d}: "
                f"{result.count} expense(s), {format_cents(result.total_cents)} total."
            )
        elif args.command == "breakdown":
            rows = category_breakdown(database_path, args.year, args.month)
            total_cents = sum(row.total_cents for row in rows)
            print(f"Category breakdown for {args.year:04d}-{args.month:02d}")
            print("Category          Total       Percent")
            print("----------------  ----------  -------")
            for row in rows:
                print(f"{row.category:<16} {format_cents(row.total_cents):>10}  {row.percentage:>6.2f}%")
            print("----------------  ----------  -------")
            print(f"Overall total: {format_cents(total_cents)}")
        elif args.command == "export":
            count = export_csv(database_path, args.file) if args.format == "csv" else export_json(database_path, args.file)
            print(f"Exported {count} expense(s) to {args.file}.")
        elif args.command == "import":
            count = import_csv(database_path, args.file) if args.format == "csv" else import_json(database_path, args.file)
            print(f"Imported {count} expense(s) from {args.file}.")
        return 0
    except (ValueError, TypeError, OSError, UnicodeError, csv.Error, sqlite3.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
