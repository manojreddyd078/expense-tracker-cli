from expense_tracker.cli import main


def test_cli_rejects_nonpositive_ids(tmp_path):
    for command in ("show", "update", "delete"):
        try:
            main(["--db", str(tmp_path / "db.sqlite"), command, "0"])
        except SystemExit as error:
            assert error.code == 2
        else:
            raise AssertionError(f"{command} accepted a nonpositive ID")


def test_cli_reports_missing_import_file(tmp_path, capsys):
    result = main([
        "--db", str(tmp_path / "db.sqlite"),
        "import", str(tmp_path / "missing.csv"), "--format", "csv",
    ])

    assert result == 2
    assert "Error:" in capsys.readouterr().err


def test_cli_reports_malformed_json_file(tmp_path, capsys):
    source = tmp_path / "bad.json"
    source.write_text("{not json", encoding="utf-8")

    result = main([
        "--db", str(tmp_path / "db.sqlite"),
        "import", str(source), "--format", "json",
    ])

    assert result == 2
    assert "invalid JSON" in capsys.readouterr().err
