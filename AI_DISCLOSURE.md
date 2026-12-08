# AI Disclosure

> ✏️ Carlos: complete every section marked **TODO** in the Release 2 part before submitting.
> The brief requires those explanations to be in *your own words* and to match the code.

## Release 1 (Practice 1)

### Tool used

- **Claude** (Anthropic), used as a coding assistant during Practice 1.

### What was AI-generated

The AI assistant drafted most of the first version of this project. I then reviewed, ran and tested it.

| Part of the project | AI involvement |
|---|---|
| `src/budget_manager/models.py` | Drafted with AI: transaction schema and allowed values |
| `src/budget_manager/validation.py` | Drafted with AI: boundary checks and error messages |
| `README.md`, `DESIGN.md` | Drafted with AI, then edited by me |

### Why I used AI

- **Speed within the sprint.** The practice is a 40-minute implementation sprint. Using AI for the first draft let me spend my time on the business rules, the boundary cases and verifying the behaviour, rather than on boilerplate.

### How I verified the AI output

- I ran every notebook cell and the full test suite (`python -m pytest -v`, 33 tests passing).
- For each behaviour I wrote down the expected result **before** running it and asserted it, so "it ran" became "it's verified".
- I checked the business decisions against the brief, in particular:
  - unknown categories are **rejected with the allowed list**, not silently mapped to `other`;
  - a data file with invalid rows opens **read-only**, so saving never silently deletes the user's rows;
  - undo is written to disk and still works after a crash and reload.
- Review caught a real bug: the duplicate-ID check originally compared only *valid* rows, so a second `T013` slipped through when the first `T013` was itself invalid. The check now runs on the raw ID before validation.

### Responsibility

I understand the code in this repository and can explain any part of it. All design decisions and the final submission are my responsibility.

---

## Release 2 (Practice 2)

### 1. Tool used and what it produced

**Tool:** Claude (Anthropic), chat session on 2026-12-08.

It generated the first versions of:
* `src/budget_manager/analysis/` → `loading.py`, `summaries.py`, `export.py`, `commands.py`
* the changes to `src/budget_manager/cli.py` (registering and dispatching the new subcommands), `pyproject.toml` (pandas dependency, version 2.0.0) and `__init__.py`
* `tests/test_analysis.py` (14 tests)
* `data/analysis_sample.csv`, `data/analysis_invalid.csv`, and the example files in `reports/`
* the Release 2 sections of `README.md` and `DESIGN.md`, and `INTERPRETATION.md`

### 2. Why I used it and what I personally designed, wrote or changed

**TODO:** why you used it, and what you decided or changed yourself. For example: reusing Practice 1's `parse_transaction`, the rule of rejecting every copy of a duplicate id, edits to code or docs, tests you added.

### 3. Two AI outputs I checked

> Both checks are real and pass in the submitted code. **TODO:** re-run them yourself, confirm the actual results, and add any correction you made.

**Check 1: monthly EUR expenses for January 2026**
* Input: `data/analysis_sample.csv`, EUR expenses dated 2026-01 (850.00 housing, 62.40 + 48.15 food, 40.00 transport, 35.50 entertainment).
* Expected (calculated by hand): 850 + 62.40 + 48.15 + 40 + 35.50 = **1,036.05 EUR**. Balance = (2,000 + 300) − 1,036.05 = **1,263.95 EUR**.
* Actual (`python -m budget_manager analyse data/analysis_sample.csv`, Monthly summary): `EUR 2026-01 2300.0 1036.05 1263.95`.
* Correction: **TODO**

**Check 2: the analysis agrees with Release 1 on the Practice 1 sample**
* Input: `data/sample_transactions.csv` (18 rows, including the duplicate `T013`).
* Expected: the same 7 valid ids that Release 1's `read_csv` accepts (T001, T002, T003, T005, T014, T015, T016). `-12.00` is reported on row 5, as in Practice 1.
* Actual: `python -m budget_manager check data/sample_transactions.csv` prints "7 valid, 11 invalid" with row 5 = `amount must be > 0 (got -12.00)…`. `test_same_valid_rows_as_release1_on_practice1_sample` passes.
* Correction: **TODO**

### 4. In my own words

**TODO: write each in your own words (3–5 sentences each):**
* **Monthly grouping:** how `year_month` is built from `date` with `.dt.to_period("M")`, why that is better than the month number, and what `monthly_summary` groups by and sums.
* **Category percentage:** what the denominator is, why it is per currency and calculated after the filter, and what happens when it is zero.
* **Invalid-row handling:** how each row is checked with `parse_transaction`, how duplicate ids are found, why rows are reported rather than fixed, and why both copies of a duplicate are excluded.
