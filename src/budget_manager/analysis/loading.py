"""Release 2: load a transactions CSV into pandas and split valid / invalid rows.

The rules are NOT re-implemented here. Every row goes through the same
``validation.parse_transaction`` used by Release 1 (add, import, interactive
mode), so the analysis and the budget manager can never disagree on what a
valid transaction is. pandas is used for reading, the column check, the
duplicate-id check and the derived columns.

Nothing here prints or modifies the input file.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..models import FIELDS
from ..validation import ValidationError, parse_transaction

COLUMNS = list(FIELDS)


class DataError(Exception):
    """The file cannot be analysed at all (missing, empty, unreadable, wrong columns)."""


def load_transactions(path: Path | str) -> pd.DataFrame:
    """Read a CSV into a DataFrame where every value is kept as the original text."""
    path = Path(path)
    if not path.is_file():
        raise DataError(f"File not found: {path}. Check the path and try again.")

    try:
        raw = pd.read_csv(path, sep=",", encoding="utf-8", dtype=str,
                          keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise DataError(f"The file {path} is empty: it has no header and no rows.")
    except (pd.errors.ParserError, UnicodeDecodeError) as error:
        raise DataError(f"Could not read {path}: {error}")

    raw.columns = [str(column).strip() for column in raw.columns]
    check_columns(raw)
    if raw.empty:
        raise DataError(f"The file {path} has a header but no transactions.")
    return raw.fillna("")


def check_columns(df: pd.DataFrame) -> None:
    """Raise DataError naming every required column that is missing."""
    missing = [column for column in COLUMNS if column not in df.columns]
    if missing:
        found = ", ".join(df.columns) or "(none)"
        raise DataError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Found: {found}. Expected: {','.join(COLUMNS)}."
        )


def validate_transactions(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (valid, invalid).

    valid   -> one row per valid transaction with typed columns (date is a
               datetime, amount a float) plus year_month, income and expense.
    invalid -> the original text of each rejected row, its spreadsheet row
               number (header = row 1) and every reason it was rejected.

    Duplicate ids: ALL rows that share an id are rejected, because we cannot
    know which of them is the real transaction.
    """
    rows = raw[COLUMNS].copy()
    ids = rows["id"].str.strip()
    duplicated_id = (ids != "") & ids.duplicated(keep=False)

    valid_records = []
    reasons = []
    for index, record in zip(rows.index, rows.to_dict("records")):
        problems = []
        try:
            tx = parse_transaction(record)
        except ValidationError as error:
            problems.extend(error.errors)
        if duplicated_id.loc[index]:
            problems.append(f"duplicate id {ids.loc[index]} (all rows with this id are excluded)")

        reasons.append("; ".join(problems))
        if not problems:
            valid_records.append({"id": tx.id, "date": tx.date, "kind": tx.kind,
                                  "category": tx.category, "amount": tx.amount,
                                  "currency": tx.currency})

    reasons = pd.Series(reasons, index=rows.index)
    is_invalid = reasons != ""

    invalid = rows.loc[is_invalid].copy()
    invalid.insert(0, "row", invalid.index + 2)
    invalid["reason"] = reasons[is_invalid]

    valid = pd.DataFrame(valid_records, columns=COLUMNS)
    return add_derived_columns(valid), invalid.reset_index(drop=True)


def add_derived_columns(valid: pd.DataFrame) -> pd.DataFrame:
    """Add year_month plus separate income and expense amount columns."""
    valid = valid.copy()
    valid["date"] = pd.to_datetime(valid["date"])
    valid["amount"] = valid["amount"].astype(float)
    valid["year_month"] = valid["date"].dt.to_period("M")
    is_income = (valid["kind"] == "income").astype(int)
    is_expense = (valid["kind"] == "expense").astype(int)
    valid["income"] = valid["amount"] * is_income
    valid["expense"] = valid["amount"] * is_expense
    return valid
