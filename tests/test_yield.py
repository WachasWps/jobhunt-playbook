from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
YIELD_PATH = ROOT / "tracker" / "yield.py"


def load_yield_module():
    spec = importlib.util.spec_from_file_location("tracker_yield", YIELD_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_raw_counts_under_five_no_percentage():
    mod = load_yield_module()
    app_rows = [
        {"company": "acme.example", "source": "ats", "outcome": "replied"},
        {"company": "beta.example", "source": "ats", "outcome": "ghosted"},
        {"company": "gamma.example", "source": "ats", "outcome": ""},
    ]
    by_channel, _ = mod.summarize_rows(app_rows, [])
    tally = by_channel["ats form"]
    assert tally.resolved == 2
    assert tally.replied == 1
    assert tally.pending == 1
    report = mod.render_report(by_channel, {})
    assert "1 of 2" in report
    assert "pending 1" in report
    assert "%" not in report


def test_percentages_at_five_or_more_resolved():
    mod = load_yield_module()
    outreach_rows = [
        {"company": "one.example", "channel": "cold email", "outcome": "replied"},
        {"company": "two.example", "channel": "cold email", "outcome": "interview"},
        {"company": "three.example", "channel": "cold email", "outcome": "no_reply"},
        {"company": "four.example", "channel": "cold email", "outcome": "ghosted"},
        {"company": "five.example", "channel": "cold email", "outcome": "rejected"},
    ]
    by_channel, _ = mod.summarize_rows([], outreach_rows)
    tally = by_channel["cold email"]
    assert tally.resolved == 5
    assert tally.replied == 2
    assert tally.interviewed == 1
    report = mod.render_report(by_channel, {})
    assert "2 of 5 (40%)" in report


def test_pending_rows_not_counted_as_resolved():
    mod = load_yield_module()
    rows = [
        {"company": "alpha.example", "channel": "referral", "outcome": ""},
        {"company": "bravo.example", "channel": "referral", "outcome": "   "},
    ]
    by_channel, _ = mod.summarize_rows([], rows)
    tally = by_channel["referral"]
    assert tally.pending == 2
    assert tally.resolved == 0
    assert tally.replied == 0
    assert tally.interviewed == 0


def test_extract_score_band_from_notes_and_columns():
    mod = load_yield_module()
    assert mod.extract_score_band({"notes": "warm intro, rank: 85"}) == "80+"
    assert mod.extract_score_band({"notes": "score=55, stretch role"}) == "40-59"
    assert mod.extract_score_band({"score": "72", "notes": ""}) == "60-79"
    assert mod.extract_score_band({"rank_score": "30", "notes": ""}) == "<40"
    assert mod.extract_score_band({"notes": "no score here"}) is None


def test_main_with_csvs_and_missing_dir(tmp_path: Path, capsys):
    mod = load_yield_module()

    missing_code = mod.main(["--dir", str(tmp_path)])
    missing_err = capsys.readouterr().err
    assert missing_code == 2
    assert "template" in missing_err.lower()

    apps_csv = tmp_path / "applications.csv"
    with apps_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["company", "source", "outcome", "notes"]
        )
        writer.writeheader()
        writer.writerow(
            {
                "company": "north.example",
                "source": "post lead",
                "outcome": "interview",
                "notes": "rank: 85",
            }
        )
        writer.writerow(
            {
                "company": "south.example",
                "source": "ats form",
                "outcome": "",
                "notes": "score=55",
            }
        )

    outreach_csv = tmp_path / "outreach-log.csv"
    with outreach_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["company", "channel", "outcome", "notes"]
        )
        writer.writeheader()
        writer.writerow(
            {
                "company": "east.example",
                "channel": "linkedin dm",
                "outcome": "replied",
                "notes": "",
            }
        )

    ok_code = mod.main(["--dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert ok_code == 0
    assert "post lead" in out
    assert "linkedin dm" in out
    assert "80+" in out
    assert "40-59" in out
