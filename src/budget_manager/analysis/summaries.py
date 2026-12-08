"""Release 2: pandas summaries of valid transactions.

Every monetary total is grouped by currency: EUR and USD are never added together.
All functions take the `valid` DataFrame produced by loading.validate_transactions.
"""

import pandas as pd


def filter_transactions(valid, month=None, category=None):
    """Keep rows for a year-month (e.g. "2026-02") and/or a category.

    The category comparison ignores upper/lower case. Raises ValueError if the
    month is not written as YYYY-MM.
    """
    mask = pd.Series(True, index=valid.index)
    if month is not None:
        check_month_format(month)
        mask = mask & (valid["year_month"].astype(str) == month)
    if category is not None:
        mask = mask & (valid["category"].str.lower() == category.strip().lower())
    return valid.loc[mask].copy()


def check_month_format(month):
    """Raise ValueError unless month looks like 2026-02."""
    try:
        pd.to_datetime(month, format="%Y-%m")
    except ValueError:
        raise ValueError(f"Invalid month '{month}'. Use the format YYYY-MM, e.g. 2026-02.")
    if len(month) != 7:
        raise ValueError(f"Invalid month '{month}'. Use the format YYYY-MM, e.g. 2026-02.")


def overview(valid):
    """Number of transactions, total income, total expenses and balance per currency."""
    summary = valid.groupby("currency", as_index=False).agg(
        transactions=("id", "size"),
        total_income=("income", "sum"),
        total_expenses=("expense", "sum"),
    )
    summary["balance"] = summary["total_income"] - summary["total_expenses"]
    return summary.round(2)


def monthly_summary(valid):
    """Income, expenses and balance for each currency and year-month."""
    summary = valid.groupby(["currency", "year_month"], as_index=False).agg(
        income=("income", "sum"),
        expenses=("expense", "sum"),
    )
    summary["balance"] = summary["income"] - summary["expenses"]
    summary["year_month"] = summary["year_month"].astype(str)
    summary = summary.sort_values(["currency", "year_month"])
    return summary.reset_index(drop=True).round(2)


def expense_ranking(valid):
    """Total spending per category, highest first, within each currency."""
    expenses = valid.loc[valid["kind"] == "expense"]
    ranking = expenses.groupby(["currency", "category"], as_index=False).agg(
        total_spent=("amount", "sum"),
        transactions=("id", "size"),
    )
    ranking = ranking.sort_values(["currency", "total_spent"], ascending=[True, False])
    return ranking.reset_index(drop=True).round(2)


def percentage(part, whole):
    """100 * part / whole, rounded to 2 decimals, or "N/A" when whole is zero."""
    if whole == 0:
        return "N/A"
    return round(100 * part / whole, 2)


def category_percentages(valid):
    """Each category's share of total expenses in the same currency.

    Denominator: the sum of all valid expense amounts in that currency (after
    any filter has been applied). A currency with no expenses gets one row
    with share_pct = "N/A" instead of a division by zero.
    """
    ranking = expense_ranking(valid)
    tables = []
    for currency in sorted(valid["currency"].unique()):
        part = ranking.loc[ranking["currency"] == currency].copy()
        whole = round(part["total_spent"].sum(), 2)
        if whole == 0:
            part = pd.DataFrame([{"currency": currency, "category": "(no expenses)",
                                  "total_spent": 0.0, "transactions": 0}])
        part["rank"] = range(1, len(part) + 1)
        part["total_expenses"] = whole
        part["share_pct"] = [percentage(spent, whole) for spent in part["total_spent"]]
        tables.append(part)

    columns = ["currency", "rank", "category", "total_spent", "transactions",
               "total_expenses", "share_pct"]
    if not tables:
        return pd.DataFrame(columns=columns)
    return pd.concat(tables, ignore_index=True)[columns]
