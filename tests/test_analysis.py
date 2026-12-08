"""Release 2 tests: pandas analysis. Run with:  python -m pytest -v

Every expected value was worked out by hand from the small CSVs in this file
(or from data/analysis_sample.csv) before running the code.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import pytest

from budget_manager.analysis.export import export_reports
from budget_manager.analysis.loading import DataError, load_transactions, validate_transactions
from budget_manager.analysis.summaries import (category_percentages, expense_ranking,
                                               filter_transactions, monthly_summary,
                                               overview, percentage)
from budget_manager.cli import main
from budget_manager.storage import read_csv

DATA = Path(__file__).resolve().parents[1] / "data"

HEADER = "id,date,kind,category,amount,currency\n"
SMALL_CSV = HEADER + (
    "T001,2026-01-01,income,salary,1000.00,EUR\n"
    "T002,2026-01-05,expense,housing,600.00,EUR\n"
    "T003,2026-01-20,expense,food,150.00,EUR\n"
    "T004,2026-02-01,income,salary,1000.00,EUR\n"
    "T005,2026-02-10,expense,food,250.00,EUR\n"
    "T006,2026-02-15,income,freelance,100.00,USD\n"
    "T007,2026-02-16,expense,education,40.00,USD\n"
)


def write_csv(tmp_path, text, name="transactions.csv"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def load_valid(path):
    valid, _ = validate_transactions(load_transactions(path))
    return valid


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# 1. Normal summary ---------------------------------------------------------
def test_overview_and_monthly_summary_keep_currencies_separate(tmp_path):
    valid = load_valid(write_csv(tmp_path, SMALL_CSV))

    result = overview(valid).set_index("currency")
    # EUR: income 1000 + 1000 = 2000; expenses 600 + 150 + 250 = 1000
    assert result.loc["EUR", "transactions"] == 5
    assert result.loc["EUR", "total_income"] == 2000.00
    assert result.loc["EUR", "total_expenses"] == 1000.00
    assert result.loc["EUR", "balance"] == 1000.00
    # USD is never added to EUR: 100 - 40 = 60
    assert result.loc["USD", "total_income"] == 100.00
    assert result.loc["USD", "balance"] == 60.00

    monthly = monthly_summary(valid)
    eur = monthly.loc[monthly["currency"] == "EUR"]
    assert list(eur["year_month"]) == ["2026-01", "2026-02"]
    assert list(eur["expenses"]) == [750.00, 250.00]
    assert list(eur["balance"]) == [250.00, 750.00]


def test_category_percentages_use_total_expenses_of_same_currency(tmp_path):
    valid = load_valid(write_csv(tmp_path, SMALL_CSV))
    shares = category_percentages(valid)
    eur = shares.loc[shares["currency"] == "EUR"]
    # denominator = 1000 EUR of expenses -> housing 600 = 60 %, food 400 = 40 %
    assert list(eur["category"]) == ["housing", "food"]
    assert list(eur["share_pct"]) == [60.0, 40.0]
    assert list(eur["total_expenses"]) == [1000.0, 1000.0]
    usd = shares.loc[shares["currency"] == "USD"]
    assert list(usd["share_pct"]) == [100.0]


def test_analysis_sample_ranking_and_size():
    valid = load_valid(DATA / "analysis_sample.csv")
    assert len(valid) == 25
    assert valid["year_month"].astype(str).nunique() == 3
    ranking = expense_ranking(valid)
    eur = ranking.loc[ranking["currency"] == "EUR"]
    assert eur.iloc[0]["category"] == "housing"
    assert eur.iloc[0]["total_spent"] == 2550.00  # 3 x 850.00


# 2. Filter -----------------------------------------------------------------
def test_filter_by_month_and_category(tmp_path):
    valid = load_valid(write_csv(tmp_path, SMALL_CSV))
    assert list(filter_transactions(valid, month="2026-01", category="FOOD")["id"]) == ["T003"]
    assert list(filter_transactions(valid, month="2026-02")["id"]) == ["T004", "T005", "T006", "T007"]


def test_filter_rejects_badly_written_month(tmp_path):
    valid = load_valid(write_csv(tmp_path, SMALL_CSV))
    with pytest.raises(ValueError):
        filter_transactions(valid, month="2026-13")


# 3. Boundary cases ---------------------------------------------------------
def test_zero_expenses_gives_na_instead_of_division_by_zero(tmp_path):
    valid = load_valid(write_csv(tmp_path, SMALL_CSV))
    shares = category_percentages(filter_transactions(valid, category="salary"))
    assert len(shares) == 1
    assert shares.loc[0, "share_pct"] == "N/A"
    assert shares.loc[0, "total_expenses"] == 0
    assert percentage(10, 0) == "N/A"
    assert percentage(1, 3) == 33.33


def test_amount_boundaries_follow_release1_rules(tmp_path):
    text = HEADER + ("T001,2026-01-01,expense,food,0.01,EUR\n"
                     "T002,2026-01-01,expense,food,1000000.00,EUR\n"
                     "T003,2026-01-01,expense,food,0,EUR\n"
                     "T004,2026-01-01,expense,food,1000000.01,EUR\n")
    valid, invalid = validate_transactions(load_transactions(write_csv(tmp_path, text)))
    assert list(valid["id"]) == ["T001", "T002"]
    assert list(invalid["id"]) == ["T003", "T004"]


def test_missing_file_empty_file_and_header_only(tmp_path):
    with pytest.raises(DataError, match="File not found"):
        load_transactions(tmp_path / "does_not_exist.csv")
    with pytest.raises(DataError, match="empty"):
        load_transactions(write_csv(tmp_path, "", "empty.csv"))
    with pytest.raises(DataError, match="no transactions"):
        load_transactions(write_csv(tmp_path, HEADER, "header_only.csv"))


def test_missing_columns_are_named(tmp_path):
    path = write_csv(tmp_path, "id,date,kind,amount\nT001,2026-01-01,income,5\n")
    with pytest.raises(DataError, match="category, currency"):
        load_transactions(path)


# 4. Invalid data -----------------------------------------------------------
def test_invalid_sample_rows_are_reported_with_reasons():
    path = DATA / "analysis_invalid.csv"
    before = file_hash(path)
    valid, invalid = validate_transactions(load_transactions(path))

    assert list(valid["id"]) == ["T001", "T002", "T016"]
    assert len(invalid) == 15
    reasons = dict(zip(invalid["row"], invalid["reason"]))
    assert reasons[4] == "duplicate id T003 (all rows with this id are excluded)"
    assert reasons[5] == reasons[4]                       # both copies rejected
    assert reasons[6] == "date '2026-02-30' is not a real calendar date"
    assert reasons[8].startswith("amount must be > 0 (got -20.00)")
    assert reasons[9] == "amount 'abc' is not a number"
    assert reasons[11] == "amount 'inf' is not a finite number"
    assert file_hash(path) == before                      # original file untouched


def test_same_valid_rows_as_release1_on_practice1_sample():
    sample = DATA / "sample_transactions.csv"
    valid = load_valid(sample)
    release1_ids = [tx.id for tx in read_csv(sample).transactions]
    assert list(valid["id"]) == release1_ids
    assert len(valid) == 7


# 5. Export and read-back ---------------------------------------------------
def test_export_then_read_back(tmp_path):
    source = write_csv(tmp_path, SMALL_CSV)
    before = file_hash(source)
    valid, invalid = validate_transactions(load_transactions(source))

    export_reports(valid, invalid, source, tmp_path / "out")

    monthly = pd.read_csv(tmp_path / "out" / "monthly_summary.csv")
    assert list(monthly.columns) == ["currency", "year_month", "income", "expenses", "balance"]
    assert len(monthly) == 3
    assert monthly.loc[0, "expenses"] == 750.00

    ranking = pd.read_csv(tmp_path / "out" / "category_ranking.csv")
    assert list(ranking.columns) == ["currency", "rank", "category", "total_spent",
                                     "transactions", "total_expenses", "share_pct"]
    assert ranking.loc[0, "category"] == "housing"
    assert ranking.loc[0, "share_pct"] == 60.0
    assert file_hash(source) == before


def test_export_refuses_to_overwrite_input(tmp_path):
    source = write_csv(tmp_path, SMALL_CSV, name="monthly_summary.csv")
    before = file_hash(source)
    valid, invalid = validate_transactions(load_transactions(source))
    with pytest.raises(DataError, match="input file"):
        export_reports(valid, invalid, source, tmp_path)
    assert file_hash(source) == before


# CLI -----------------------------------------------------------------------
def test_cli_analysis_commands_and_exit_codes(tmp_path, capsys):
    source = write_csv(tmp_path, SMALL_CSV)
    lines = []
    assert main(["analyse", str(source)], out=lines.append) == 0
    assert any("housing" in line for line in lines)
    assert main(["export", str(source), "--out-dir", str(tmp_path / "r")], out=lines.append) == 0
    assert (tmp_path / "r" / "category_ranking.csv").exists()
    assert main(["analyse", str(tmp_path / "missing.csv")], out=lines.append) == 1
    assert main(["filter", str(source), "--month", "January"], out=lines.append) == 2
    assert "File not found" in capsys.readouterr().err
