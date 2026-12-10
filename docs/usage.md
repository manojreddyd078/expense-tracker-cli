# expense-tracker-cli usage

This guide covers the complete command-line interface. Examples use PowerShell
syntax and synthetic records only.

## Install and choose a database

From the repository root:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -e ".[test]"
expense-tracker --help
```

Every command accepts the optional global `--db PATH` argument. If it is
omitted, the CLI uses the path in `EXPENSE_TRACKER_DB`, or
`data/expenses.db` when that variable is not set. The examples below keep the
demo database in the system temporary directory:

```powershell
$demoDb = Join-Path $env:TEMP "expense-tracker-demo.db"
Remove-Item $demoDb -ErrorAction SilentlyContinue
```

## Commands and arguments

### Add and show an expense

`add AMOUNT CATEGORY DATE [--description TEXT]` stores one expense. Amounts
must be positive and have at most two decimal places. Dates use `YYYY-MM-DD`.

```powershell
expense-tracker --db $demoDb add 12.50 food 2026-01-05 --description "Lunch"
expense-tracker --db $demoDb show 1
```

The `show ID` command prints one record. IDs are positive integers assigned by
the database.

### List and filter expenses

`list [--category CATEGORY] [--start-date YYYY-MM-DD] [--end-date YYYY-MM-DD]`
lists records in date and ID order. Filters can be combined and date bounds are
inclusive.

```powershell
expense-tracker --db $demoDb list
expense-tracker --db $demoDb list --category food
expense-tracker --db $demoDb list --start-date 2026-01-01 --end-date 2026-01-31
expense-tracker --db $demoDb list --category food --start-date 2026-01-01 --end-date 2026-01-31
```

### Update and delete

`update ID [--amount AMOUNT] [--category CATEGORY] [--description TEXT] [--date YYYY-MM-DD]`
changes only the supplied fields.

```powershell
expense-tracker --db $demoDb update 1 --amount 13.00 --description "Team lunch"
expense-tracker --db $demoDb show 1
expense-tracker --db $demoDb delete 1
```

`delete ID` removes the record. Both update and delete report an error when the
ID does not exist.

### Categories

```powershell
expense-tracker categories
```

Supported categories are `education`, `entertainment`, `food`, `healthcare`,
`housing`, `other`, `shopping`, `transport`, and `utilities`.

### Summaries and category breakdowns

`summary YEAR MONTH` reports the count and total for one calendar month.
`breakdown YEAR MONTH` reports totals and percentages by category.

```powershell
expense-tracker --db $demoDb summary 2026 1
expense-tracker --db $demoDb breakdown 2026 1
```

### Import and export

CSV and JSON imports validate every record before inserting them in one
transaction. Both formats use the fields `amount`, `category`, `description`,
and `date`; amounts and dates follow the rules above.

```powershell
$csvDb = Join-Path $env:TEMP "expense-tracker-csv.db"
$jsonDb = Join-Path $env:TEMP "expense-tracker-json.db"
expense-tracker --db $csvDb import data\sample_expenses.csv --format csv
expense-tracker --db $csvDb export .\sample-output.csv --format csv
expense-tracker --db $jsonDb import data\sample_expenses.json --format json
expense-tracker --db $jsonDb export .\sample-output.json --format json
```

The sample files contain equivalent synthetic records. Export destinations may
be any writable path; the examples create files in the current directory.

To clean up the demo database and generated exports:

```powershell
Remove-Item $demoDb, $csvDb, $jsonDb, .\sample-output.csv, .\sample-output.json -ErrorAction SilentlyContinue
```
