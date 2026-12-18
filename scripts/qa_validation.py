"""
qa_validation.py

Runs basic data quality checks against the CSV exports in data_export/ and
writes a short markdown summary to data_quality_report.md at the project
root. Run export_or_generate_csvs.py first so the CSVs exist.

Checks performed:
    1. Null checks       - required columns have no missing values
    2. Duplicate IDs      - primary/composite keys are unique per file
    3. Negative values     - quantities, prices, costs, stock are not negative
    4. Orphan foreign keys - orders_fact customer_id/product_id exist in
                              customers_crm / products_dim

Usage:
    python qa_validation.py
"""

from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data_export"
REPORT_PATH = PROJECT_ROOT / "data_quality_report.md"

REQUIRED_COLUMNS = {
    "customers_crm.csv": ["customer_id", "first_name", "last_name", "email", "segment"],
    "orders_fact.csv": ["order_id", "customer_id", "product_id", "quantity", "unit_price", "unit_cost"],
    "products_dim.csv": ["product_id", "product_name", "category", "current_price", "unit_cost"],
    "monthly_revenue.csv": ["year", "month", "category", "units_sold", "revenue"],
}


def load_csvs():
    frames = {}
    for filename in REQUIRED_COLUMNS:
        path = DATA_DIR / filename
        if not path.exists():
            raise FileNotFoundError(
                f"{path} not found. Run data_export/export_or_generate_csvs.py first."
            )
        frames[filename] = pd.read_csv(path)
    return frames


def check_nulls(frames):
    results = []
    for filename, required_cols in REQUIRED_COLUMNS.items():
        df = frames[filename]
        for col in required_cols:
            null_count = int(df[col].isna().sum())
            results.append(
                {
                    "check": f"Null check: {filename} / {col}",
                    "passed": null_count == 0,
                    "detail": "no missing values" if null_count == 0 else f"{null_count} missing values",
                }
            )
    return results


def check_duplicate_ids(frames):
    results = []

    dup_customers = frames["customers_crm.csv"]["customer_id"].duplicated().sum()
    results.append(
        {
            "check": "Duplicate IDs: customers_crm.csv / customer_id",
            "passed": dup_customers == 0,
            "detail": "no duplicates" if dup_customers == 0 else f"{dup_customers} duplicate customer_id values",
        }
    )

    dup_products = frames["products_dim.csv"]["product_id"].duplicated().sum()
    results.append(
        {
            "check": "Duplicate IDs: products_dim.csv / product_id",
            "passed": dup_products == 0,
            "detail": "no duplicates" if dup_products == 0 else f"{dup_products} duplicate product_id values",
        }
    )

    # OrderItem's real-world primary key is (OrderID, ProductID)
    orders_fact = frames["orders_fact.csv"]
    dup_lines = orders_fact.duplicated(subset=["order_id", "product_id"]).sum()
    results.append(
        {
            "check": "Duplicate IDs: orders_fact.csv / (order_id, product_id)",
            "passed": dup_lines == 0,
            "detail": "no duplicates" if dup_lines == 0 else f"{dup_lines} duplicate order line items",
        }
    )

    monthly = frames["monthly_revenue.csv"]
    dup_months = monthly.duplicated(subset=["year", "month", "category"]).sum()
    results.append(
        {
            "check": "Duplicate IDs: monthly_revenue.csv / (year, month, category)",
            "passed": dup_months == 0,
            "detail": "no duplicates" if dup_months == 0 else f"{dup_months} duplicate year/month/category rows",
        }
    )
    return results


def check_negative_values(frames):
    results = []

    orders_fact = frames["orders_fact.csv"]
    negative_checks = {
        "quantity": orders_fact["quantity"] <= 0,
        "unit_price": orders_fact["unit_price"] < 0,
        "unit_cost": orders_fact["unit_cost"] < 0,
    }
    for col, mask in negative_checks.items():
        bad_count = int(mask.sum())
        results.append(
            {
                "check": f"Negative/invalid value check: orders_fact.csv / {col}",
                "passed": bad_count == 0,
                "detail": "all valid" if bad_count == 0 else f"{bad_count} rows with an invalid {col}",
            }
        )

    products_dim = frames["products_dim.csv"]
    product_checks = {
        "current_price": products_dim["current_price"] < 0,
        "unit_cost": products_dim["unit_cost"] < 0,
        "stock_qty": products_dim["stock_qty"] < 0,
    }
    for col, mask in product_checks.items():
        bad_count = int(mask.sum())
        results.append(
            {
                "check": f"Negative/invalid value check: products_dim.csv / {col}",
                "passed": bad_count == 0,
                "detail": "all valid" if bad_count == 0 else f"{bad_count} rows with a negative {col}",
            }
        )
    return results


def check_orphan_foreign_keys(frames):
    results = []
    orders_fact = frames["orders_fact.csv"]

    known_customers = set(frames["customers_crm.csv"]["customer_id"])
    orphan_customers = (~orders_fact["customer_id"].isin(known_customers)).sum()
    results.append(
        {
            "check": "Orphan FK: orders_fact.customer_id -> customers_crm.customer_id",
            "passed": orphan_customers == 0,
            "detail": "no orphans" if orphan_customers == 0 else f"{orphan_customers} rows reference an unknown customer_id",
        }
    )

    known_products = set(frames["products_dim.csv"]["product_id"])
    orphan_products = (~orders_fact["product_id"].isin(known_products)).sum()
    results.append(
        {
            "check": "Orphan FK: orders_fact.product_id -> products_dim.product_id",
            "passed": orphan_products == 0,
            "detail": "no orphans" if orphan_products == 0 else f"{orphan_products} rows reference an unknown product_id",
        }
    )
    return results


def write_report(all_results):
    passed = sum(1 for r in all_results if r["passed"])
    total = len(all_results)

    lines = [
        "# Data Quality Report",
        "",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"Source: `data_export/` CSVs",
        "",
        f"**{passed}/{total} checks passed.**",
        "",
        "| Check | Result | Detail |",
        "|---|---|---|",
    ]
    for r in all_results:
        status = "PASS" if r["passed"] else "FAIL"
        lines.append(f"| {r['check']} | {status} | {r['detail']} |")

    lines.append("")
    if passed == total:
        lines.append("No data quality issues found.")
    else:
        lines.append(f"{total - passed} check(s) failed - see the table above.")

    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    frames = load_csvs()

    all_results = []
    all_results += check_nulls(frames)
    all_results += check_duplicate_ids(frames)
    all_results += check_negative_values(frames)
    all_results += check_orphan_foreign_keys(frames)

    write_report(all_results)

    passed = sum(1 for r in all_results if r["passed"])
    total = len(all_results)
    print(f"Ran {total} checks, {passed} passed. Report written to {REPORT_PATH}")


if __name__ == "__main__":
    main()
