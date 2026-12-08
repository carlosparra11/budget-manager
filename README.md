# Personal Budget Manager — Release 2

A command-line budget manager. **Release 1** (Practice 1) has the reliable core: you can add, list and report transactions, save and load them from CSV, undo the last change, and import a CSV.
**Release 2** (Practice 2) adds a **pandas analysis** of any transactions CSV. It produces a data-quality report, an overview, a monthly summary, an expense ranking and category percentages, all calculated separately for each currency, plus CSV exports. See [Release 2 — pandas analysis](#release-2--pandas-analysis).

**Reviewed commit:** `d0a9d3c3e0837a325994fbb311b69ef5939858fa` (Release 2 code, tests, data and reports). The only later commit adds this line.

Python 3.10+ is required (developed on 3.13). Release 2 needs `pandas`, and the tests need `pytest`.

## Setup

```bash
cd budget-manager
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install pandas pytest       # or: pip install -e . pytest
```

## Run

Run these from the project root, with `src` on the path:

```bash
export PYTHONPATH=src              # Windows PowerShell: $env:PYTHONPATH="src"
python -m budget_manager           # interactive menu (default)
```

Or use one-shot commands:

```bash
python -m budget_manager add --kind income  --category salary --amount 2500 --date 2026-09-01
python -m budget_manager add --kind expense --category food   --amount 18.50
python -m budget_manager list   --month 2026-09
python -m budget_manager report --kind expense
python -m budget_manager undo
python -m budget_manager import data/sample_transactions.csv
```

Data is stored in `data/transactions.csv` by default. Use `--file PATH` to pick a different file.
(If you'd rather not set `PYTHONPATH`, run `pip install -e .` and then the `budget` command.)

## Release 2 — pandas analysis

The Release 2 commands take the CSV to analyse as an argument. They **only read it**: the file is never modified, and invalid rows are never deleted or corrected.
Run them from the project root with `PYTHONPATH=src` set, as above.

### Commands

Analyse a supplied file. This prints the data-quality report, overview, monthly summary, expense ranking and category %:

```bash
python -m budget_manager analyse data/analysis_sample.csv
python -m budget_manager analyse data/analysis_invalid.csv     # 15 invalid rows listed, 3 analysed
python -m budget_manager check   data/analysis_invalid.csv     # only the data-quality report
```

Filter transactions by year-month and/or category (the category ignores upper/lower case):

```bash
python -m budget_manager filter  data/analysis_sample.csv --month 2026-02
python -m budget_manager filter  data/analysis_sample.csv --category food
python -m budget_manager filter  data/analysis_sample.csv --month 2026-02 --category food
python -m budget_manager analyse data/analysis_sample.csv --month 2026-03   # every summary for one month
```

Export the reports:

```bash
python -m budget_manager export data/analysis_sample.csv  --out-dir reports
python -m budget_manager export data/analysis_invalid.csv --out-dir reports/invalid_example
python -m budget_manager export data/analysis_sample.csv  --out-dir reports/march --month 2026-03
```

Each export writes `monthly_summary.csv` (`currency, year_month, income, expenses, balance`), `category_ranking.csv` (`currency, rank, category, total_spent, transactions, total_expenses, share_pct`) and `invalid_rows.csv` (`row, id, …, reason`).
The examples above are already committed in `reports/`.
If an output file would have the same path as the input file, the export is refused.

Exit codes: `0` success, `1` the data cannot be analysed (missing, empty or unreadable file, missing columns, no valid rows), `2` invalid arguments (e.g. `--month 2026-13`). Error messages go to stderr.

### Example

```text
$ python -m budget_manager filter data/analysis_sample.csv --month 2026-02 --category food
Read 25 rows from data/analysis_sample.csv: 25 valid, 0 invalid.

=== Transactions (month=2026-02, category=food) ===
  id       date    kind category  amount currency
T010 2026-02-06 expense     food    71.2      EUR
T014 2026-02-20 expense     food    55.3      EUR

=== Overview of the filtered transactions ===
currency  transactions  total_income  total_expenses  balance
     EUR             2           0.0           126.5   -126.5
```

### Validation in Release 2

Every row is checked with the **same** `parse_transaction` as Release 1, so the [business rules](#business-rules-acceptance-criteria) below apply unchanged.
Run on the Practice 1 file `data/sample_transactions.csv`, the analysis finds the same 7 valid rows as `import`.

* **Missing file, empty file, header-only file, missing columns:** a clear message is shown and the exit code is 1.
* **Invalid rows** are excluded from every total and listed with their spreadsheet row number (header = row 1) and **every** reason.
* **Duplicate IDs:** *all* rows sharing an id are excluded, because the program can't know which one is real. This is stricter than Release 1's ledger, which keeps the first copy. See DESIGN.md.

### Category percentage

`share_pct = 100 × category expenses ÷ total_expenses`. Here `total_expenses` (the **denominator**, shown in its own column) is the sum of all valid *expenses* in the **same currency**, after any `--month` / `--category` filter. Income is never part of it.
If there are no expenses (e.g. `--category salary`), the share is `N/A` instead of a division by zero.

### Sample data

* `data/analysis_sample.csv`: 25 valid transactions, January–March 2026, income and expenses, 10 categories, EUR and USD.
* `data/analysis_invalid.csv`: 18 rows with 3 valid and 15 invalid. The invalid cases include a duplicate id (`T003` twice), invalid dates (`2026-02-30`, `15/02/2026`), invalid amounts (`-20.00`, `abc`, `0`, `inf`, `12.345`, blank), an invalid kind, category, currency and id.

### Interpretation

See [INTERPRETATION.md](INTERPRETATION.md).

## Example session (Release 1)

```text
$ python -m budget_manager add --kind expense --category food --amount 18,50
Error: transaction rejected:
  - amount '18,50' uses a comma; use a dot for decimals, e.g. 18.50

$ python -m budget_manager report
=== EUR (2 transaction(s)) ===
  Income :      2500.00
  Expense:        18.50
  Balance:      2481.50
  Expenses by category:
    food               18.50  (100.0%)
```

## Test

```bash
python -m pytest -v
```

There are 47 tests: 33 for Release 1 in `tests/test_budget_manager.py` and 14 for Release 2 in `tests/test_analysis.py`.

Release 2 tests (expected values calculated by hand):
- **Normal summary:** totals per currency, monthly expenses and balance, category shares (60 % / 40 %), and the sample ranking (housing = 2,550.00).
- **Filter:** month + category returns exactly `T003`. An invalid month raises an error.
- **Boundary:** zero expenses gives `N/A`. `0.01` and `1,000,000.00` are accepted while `0` and `1,000,000.01` are rejected. Missing, empty and header-only files are handled. Missing columns are named.
- **Invalid data:** every bad row in `analysis_invalid.csv` has its exact reason, both duplicate copies are rejected, and the file hash is unchanged. On the Practice 1 sample, the analysis finds the same valid rows as Release 1.
- **Export / read-back:** exported CSVs are read back with the expected columns and values, and exporting over the input file is refused.
- **CLI:** `analyse` / `export` return exit code 0, a missing file returns 1, and a bad month returns 2.

Release 1 tests (33), grouped as follows:
- **Normal path:** add → list → report, with exact totals.
- **Boundaries:** `0.01` and `1,000,000.00` are accepted. `0`, `-12`, `1,000,000.01` and `18.505` are rejected. A leap day is valid and `2026-02-30` is rejected.
- **Malformed input:** the sample file's bad rows each come back with their row number. A wrong header is a file-level error.
- **Persistence:** saving and reloading gives back the same data, transactions survive a restart, a rejected add leaves the file untouched, and a failed save leaves memory unchanged.
- **Undo (stretch):** undo is written to disk and still works after a crash and reload.
- **CLI:** an end-to-end journey, and interactive re-prompting after bad answers.

## Notebook

Open `notebooks/practice1_notebook.ipynb` (Jupyter or VS Code) and choose *Run All*. Each section states a prediction first, then asserts it. It runs in a temp folder, so your real data is never touched.

## Business rules (acceptance criteria)

| Rule | Example input | Result |
|---|---|---|
| Amount must be > 0 | `-12.00`, `0` | Rejected: "amount must be > 0" |
| Max 2 decimals, dot separator | `64.999`, `18,50` | Rejected (never rounded or reinterpreted) |
| Amount ≤ 1,000,000.00 | `1000000.01` | Rejected |
| Date is a real ISO date | `04/09/2026`, `2026-02-30` | Rejected |
| `kind` ∈ {expense, income} | `refund` | Rejected |
| Category is controlled vocabulary per kind | `gadgets`, or `food` as income | **Rejected, and the allowed list is shown** (the unknown-category policy) |
| Currency ∈ {EUR, USD, GBP} | `JPY` | Rejected |
| IDs unique, format `T001` | Two rows with `T013` | Second one rejected |
| Whitespace and case are trimmed | ` Food `, `eur` | Accepted as `food`, `EUR` |
| Reports never mix currencies | EUR + USD rows | One block per currency |
| A file with invalid rows is read-only | Edit `sample_transactions.csv` | Rows are listed; add/undo are blocked |

Allowed categories:
- **Expense:** food, housing, transport, utilities, health, entertainment, education, other.
- **Income:** salary, freelance, gift, other.

## Sample data

`data/sample_transactions.csv` has 18 rows. Seven are valid, and the rest each break one rule.
Run `python -m budget_manager import data/sample_transactions.csv` to see every rule fire with its row number.

## Project layout

```
src/budget_manager/
  models.py      Transaction schema + allowed values
  validation.py  boundary checks with actionable messages
  services.py    add / filter / summarise / undo / import
  storage.py     CSV load/save (atomic writes)
  cli.py         argparse + interactive menu, no business logic
  analysis/      Release 2 (pandas)
    loading.py     read CSV, check columns, split valid/invalid (reuses parse_transaction)
    summaries.py   overview, monthly summary, ranking, percentages, filter
    export.py      report CSVs (never over the input file)
    commands.py    analyse / check / filter / export subcommands
data/            sample_transactions.csv (Release 1), analysis_sample.csv, analysis_invalid.csv
reports/         exported example reports (Release 2)
tests/           pytest suite (test_budget_manager.py, test_analysis.py)
notebooks/       practice1_notebook.ipynb (Think → Predict → Test evidence)
```

## Known limitations

- There is no currency conversion. Totals are reported separately for each currency.
- Undo only goes back one step at a time, always removing the **last row in the file**. There is no redo, and you can't undo an edit, because editing isn't supported yet.
- No edit or delete by ID yet.
- One user and one process. If two copies of the program write to the same file at once, the last write wins.
- The category and currency lists are hard-coded in `models.py`. They aren't configurable.
- Release 2: the analysis never converts currencies, so there is no grand total across EUR and USD.
- Release 2: rows with a duplicate id are all excluded until the file is fixed. This can hide one genuine transaction.
- Release 2: exports reuse fixed file names and overwrite earlier reports in the same `--out-dir`. They never overwrite the input.
- Release 2: validation is row-by-row (it reuses `parse_transaction`). That is fine for personal budgets but slower than vectorised pandas for very large files.
- Amounts are stored as `float`. That is fine at 2-decimal precision for these sizes, but `Decimal` would be safer (planned for Release 2).
