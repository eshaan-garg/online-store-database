"""Convert both sheets of raw/online_retail_II.xlsx into one UTF-8 CSV.

Usage (from anywhere):
    pip install pandas openpyxl
    python scripts/convert_retail.py
"""

from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"
SOURCE = RAW_DIR / "online_retail_II.xlsx"
TARGET = RAW_DIR / "online_retail_ii.csv"


def main():
    sheets = pd.read_excel(
        SOURCE,
        sheet_name=None,
        dtype={"Invoice": str, "StockCode": str},
        # Only an empty cell is missing. Text such as "NA" stays as written.
        keep_default_na=False,
        na_values=[""],
    )
    if len(sheets) != 2:
        raise ValueError(f"Expected 2 sheets, found {len(sheets)}: {list(sheets)}")

    for name, frame in sheets.items():
        print(f"{name}: {len(frame):,} rows")

    data = pd.concat(sheets.values(), ignore_index=True)
    data.to_csv(TARGET, index=False, encoding="utf-8", lineterminator="\n")
    print(f"Wrote {len(data):,} rows to {TARGET}")


if __name__ == "__main__":
    main()
