import os
from pathlib import Path
import shutil
import subprocess
import sys


PROJECT_ROOT = Path(__file__).parents[1]


def run_cli(database: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    executable = shutil.which("expense-tracker")
    if executable:
        command = [executable]
        environment = None
    else:
        command = [sys.executable, "-m", "expense_tracker.cli"]
        environment = os.environ.copy()
        source = str(PROJECT_ROOT / "src")
        environment["PYTHONPATH"] = source + os.pathsep + environment.get("PYTHONPATH", "")
    return subprocess.run(
        command + ["--db", str(database), *arguments],
        cwd=PROJECT_ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )


def test_installed_cli_crud_filter_and_reports(tmp_path):
    database = tmp_path / "e2e.db"

    added = run_cli(database, "add", "10.00", "food", "2026-12-01", "--description", "Lunch")
    assert added.returncode == 0
    assert "Added expense #1" in added.stdout
    assert run_cli(database, "add", "5.00", "transport", "2026-12-02").returncode == 0

    listed = run_cli(database, "list", "--category", "FOOD", "--start-date", "2026-12-01", "--end-date", "2026-12-01")
    assert listed.returncode == 0
    assert "Lunch" in listed.stdout
    assert "transport" not in listed.stdout
    assert "15.00" in run_cli(database, "summary", "2026", "12").stdout
    assert "food" in run_cli(database, "breakdown", "2026", "12").stdout

    shown = run_cli(database, "show", "1")
    assert shown.returncode == 0 and "$10.00" in shown.stdout
    updated = run_cli(database, "update", "1", "--amount", "12.00", "--category", "shopping")
    assert updated.returncode == 0
    assert "$12.00" in run_cli(database, "show", "1").stdout
    assert "17.00" in run_cli(database, "summary", "2026", "12").stdout

    deleted = run_cli(database, "delete", "2")
    assert deleted.returncode == 0
    assert "1 expense(s)" in run_cli(database, "summary", "2026", "12").stdout


def test_installed_cli_csv_and_json_round_trips(tmp_path):
    source = tmp_path / "source.db"
    csv_file = tmp_path / "expenses.csv"
    json_file = tmp_path / "expenses.json"
    assert run_cli(source, "add", "3.25", "food", "2026-12-03").returncode == 0

    assert run_cli(source, "export", str(csv_file), "--format", "csv").returncode == 0
    csv_db = tmp_path / "csv.db"
    imported_csv = run_cli(csv_db, "import", str(csv_file), "--format", "csv")
    assert imported_csv.returncode == 0
    assert "$3.25" in run_cli(csv_db, "show", "1").stdout

    assert run_cli(source, "export", str(json_file), "--format", "json").returncode == 0
    json_db = tmp_path / "json.db"
    imported_json = run_cli(json_db, "import", str(json_file), "--format", "json")
    assert imported_json.returncode == 0
    assert "$3.25" in run_cli(json_db, "show", "1").stdout
