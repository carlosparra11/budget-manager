"""Release 2 commands: analyse, check, filter, export.

Printing and argument handling only; the work is done in loading.py,
summaries.py and export.py. Data goes to `out` (stdout); error messages go to
`err` (stderr). Exit codes: 0 success, 1 the data cannot be analysed,
2 invalid arguments (e.g. a badly written --month).
"""
from __future__ import annotations

import sys

from .export import export_reports
from .loading import DataError, load_transactions, validate_transactions
from .summaries import (category_percentages, expense_ranking, filter_transactions,
                        monthly_summary, overview)

ANALYSIS_COMMANDS = ("analyse", "check", "filter", "export")


def print_error(message: str) -> None:
    print(message, file=sys.stderr)


def add_analysis_parsers(sub) -> None:
    """Register the Release 2 subcommands on the main argparse parser."""
    analyse = sub.add_parser("analyse", help="validate a CSV and print all pandas summaries")
    analyse.add_argument("path", help="transactions CSV to analyse (it is never modified)")
    add_filter_options(analyse)

    check = sub.add_parser("check", help="list the invalid rows of a CSV and why")
    check.add_argument("path", help="transactions CSV to check")

    filter_cmd = sub.add_parser("filter", help="show transactions for a month and/or category")
    filter_cmd.add_argument("path", help="transactions CSV")
    add_filter_options(filter_cmd)

    export = sub.add_parser("export", help="write monthly summary and category ranking CSVs")
    export.add_argument("path", help="transactions CSV")
    export.add_argument("--out-dir", default="reports",
                        help="folder for the report files (default: reports)")
    add_filter_options(export)


def add_filter_options(command) -> None:
    command.add_argument("--month", help="year-month to keep, e.g. 2026-02")
    command.add_argument("--category", help="category to keep, e.g. food")


def show(out, title, table) -> None:
    out(f"\n=== {title} ===")
    out("(no rows)" if table.empty else table.to_string(index=False))


def describe_filter(args) -> str:
    parts = []
    if args.month:
        parts.append(f"month={args.month}")
    if args.category:
        parts.append(f"category={args.category}")
    return ", ".join(parts) if parts else "none"


def load_valid(path, out):
    """Load + validate, print the data-quality report, return (valid, invalid)."""
    raw = load_transactions(path)
    valid, invalid = validate_transactions(raw)
    out(f"Read {len(raw)} rows from {path}: {len(valid)} valid, {len(invalid)} invalid.")
    if not invalid.empty:
        show(out, "Invalid rows (excluded from the analysis; the file is not modified)", invalid)
    if valid.empty:
        raise DataError("No valid transactions to analyse. Fix the rows listed above.")
    return valid, invalid


def run_analyse(args, out) -> int:
    valid, _ = load_valid(args.path, out)
    selected = filter_transactions(valid, args.month, args.category)
    out(f"\nFilter: {describe_filter(args)} -> {len(selected)} transaction(s)")
    if selected.empty:
        out("No transactions match this filter.")
        return 0
    show(out, "Overview by currency", overview(selected))
    show(out, "Monthly summary", monthly_summary(selected))
    show(out, "Expense ranking", expense_ranking(selected))
    show(out, "Share of total expenses (denominator = all expenses in the same currency)",
         category_percentages(selected))
    return 0


def run_check(args, out) -> int:
    load_valid(args.path, out)
    return 0


def run_filter(args, out) -> int:
    if args.month is None and args.category is None:
        print_error("Error: filter needs --month and/or --category")
        return 2
    valid, _ = load_valid(args.path, out)
    selected = filter_transactions(valid, args.month, args.category)
    table = selected[["id", "date", "kind", "category", "amount", "currency"]].copy()
    table["date"] = table["date"].dt.strftime("%Y-%m-%d")
    show(out, f"Transactions ({describe_filter(args)})", table)
    if not selected.empty:
        show(out, "Overview of the filtered transactions", overview(selected))
    return 0


def run_export(args, out) -> int:
    valid, invalid = load_valid(args.path, out)
    selected = filter_transactions(valid, args.month, args.category)
    if selected.empty:
        print_error("Error: no transactions match this filter; nothing exported.")
        return 1
    written = export_reports(selected, invalid, args.path, args.out_dir)
    out(f"\nFilter: {describe_filter(args)}")
    for path in written:
        out(f"Wrote {path}")
    return 0


RUNNERS = {"analyse": run_analyse, "check": run_check,
           "filter": run_filter, "export": run_export}


def run_analysis_command(args, out=print) -> int:
    try:
        return RUNNERS[args.command](args, out)
    except DataError as error:
        print_error(f"Error: {error}")
        return 1
    except ValueError as error:  # e.g. --month 2026-13
        print_error(f"Error: {error}")
        return 2
