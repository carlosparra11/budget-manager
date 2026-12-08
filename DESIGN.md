# Design Rationale

The program is split into layers: CLI → service → validation/models → storage. Each layer has one job.
`validation.parse_transaction` is the **only** way raw text becomes a `Transaction`.
Interactive answers, command-line flags and CSV rows all go through it, so they all follow the same rules.

The key business decision is how the program treats a data file that contains invalid rows.
It could drop those rows silently, or "fix" them (for example, turn `-12` into `12`).
Either would make the report look clean while hiding real money movements from the user.
Instead, the file loads in **read-only** mode. Valid rows are shown, and every invalid row is reported with its row number ("Row 5: amount must be > 0").
Any write is refused until the user fixes those rows, because saving would rewrite the file without them.

Undo (the stretch goal) follows the same idea of trust. Every change is written to disk **before** it is applied in memory, using an atomic temp-file + `os.replace` write.
"Last transaction" is defined as the last row in the file, not as an in-memory history list.
So undo gives the same result whether or not the program crashed and was restarted in between.

## Exit ticket notes

- **Verified:** `test_undo_after_crash_and_reload`. It adds T001 and T002, discards the service, reloads from disk, and undoes. The test asserts that the file then contains only `T001`.
- **Boundary that changed the design:** the duplicate-ID check. At first it only compared *valid* rows, so a repeated `T013` slipped through when the first `T013` was itself invalid. The check now runs on the raw ID before validation.
- **Next refactor (Release 2):** change `amount` from `float` to `decimal.Decimal`, and give `BudgetService` an operation log so it can support multi-step undo and edit/delete by ID.

---

# Release 2 (Practice 2): pandas analysis

## Cleaning decision: report, don't repair, and reject every copy of a duplicate id

The analysis keeps the Release 1 principle: an invalid row is **excluded and reported with its reasons**, never corrected and never deleted from the file.
For example, `2026-02-30` is not moved to another date, `-20.00` is not turned into an expense of 20.00, and `12.345` is not rounded.
The input file is only read (`pd.read_csv(..., dtype=str)`), so the report can show exactly what was written, such as `abc` or `15/02/2026`.

Duplicate ids are handled more strictly than in the Release 1 ledger. `ids.duplicated(keep=False)` marks **every** row that shares an id, and all of them are excluded.
The ledger can keep the first `T013` because the file becomes read-only anyway until the user fixes it.
The analysis, however, has to calculate totals, and including either copy would be a guess. In `analysis_invalid.csv` the two `T003` rows are different transactions (transport 40.00 vs entertainment 30.00).
The trade-off is that one genuine transaction may be left out until the duplicate is fixed, but the total is never silently wrong.

## Architectural choice: one rule set, with pandas used for the table work

`analysis/loading.py` does **not** re-implement the business rules. Each row goes through the existing `validation.parse_transaction`.
So "valid" means exactly the same thing for `add`, `import`, the interactive menu and the analysis, and the two releases can't drift apart.
(`test_same_valid_rows_as_release1_on_practice1_sample` checks this.)
pandas does what it is good at: reading the CSV, checking the columns, finding duplicate ids, the derived columns (`year_month` via `.dt.to_period("M")`, `income` / `expense` via boolean flags), `groupby` summaries, filtering and CSV export.

The Release 2 code follows the same layering as Release 1:
* `loading.py` and `summaries.py` take and return DataFrames. They never print.
* `export.py` is the only module that writes files.
* `commands.py` only parses arguments, prints and chooses exit codes.

`cli.py` hands the four new subcommands to `commands.py` before it creates a `BudgetService`, so the analysis never opens the ledger file for writing.
