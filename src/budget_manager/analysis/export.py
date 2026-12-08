"""Writing report CSV files without ever touching the original transaction file."""

from pathlib import Path

from .summaries import category_percentages, monthly_summary
from .loading import DataError

MONTHLY_FILE = "monthly_summary.csv"
RANKING_FILE = "category_ranking.csv"
INVALID_FILE = "invalid_rows.csv"


def export_reports(valid, invalid, input_path, out_dir):
    """Write the monthly summary, category ranking and invalid rows to out_dir.

    Returns the list of written paths. Raises DataError if any output file
    would have the same path as the input file.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs = {
        out_dir / MONTHLY_FILE: monthly_summary(valid),
        out_dir / RANKING_FILE: category_percentages(valid),
        out_dir / INVALID_FILE: invalid,
    }

    input_resolved = Path(input_path).resolve()
    for target in outputs:
        if target.resolve() == input_resolved:
            raise DataError(
                f"Refusing to export: {target} is the input file. Choose another --out-dir."
            )

    for target, table in outputs.items():
        table.to_csv(target, index=False, encoding="utf-8")
    return list(outputs)
