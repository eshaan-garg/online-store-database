# Databricks notebook source
# MAGIC %md
# MAGIC # Shared names and run logging
# MAGIC Not run on its own. The other notebooks load it with `%run ./_common`.

# COMMAND ----------

import json
from datetime import datetime, timezone

SCHEMA = "workspace.online_store"
VOLUME = "/Volumes/workspace/online_store/raw"
CSV_PATH = f"{VOLUME}/online_retail_ii.csv"
EXPORT_DIR = f"{VOLUME}/export"


def table(name):
    return f"{SCHEMA}.{name}"


def save(df, name):
    """Replace a Delta table with the contents of df."""
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(table(name))


def cancelled_amounts():
    """Cancelled value per row as a positive amount. Used wherever revenue is netted."""
    return (
        spark.table(table("silver_cancellations"))
        .filter("price > 0 AND quantity IS NOT NULL AND invoice_ts IS NOT NULL")
        .selectExpr(
            "customer_id",
            "to_date(invoice_ts) AS invoice_date",
            "CAST(ABS(quantity * price) AS DECIMAL(18,4)) AS amount",
        )
    )


def log_run(notebook, step, rows_in, rows_out, rows_dropped, checks):
    """Append one row to pipeline_run_log, then stop the notebook if any check failed."""
    checks = {name: bool(passed) for name, passed in checks.items()}
    failed = [name for name, passed in checks.items() if not passed]
    row = (
        datetime.now(timezone.utc),
        notebook,
        step,
        int(rows_in),
        int(rows_out),
        int(rows_dropped),
        json.dumps(checks),
        not failed,
    )
    schema = (
        "run_ts timestamp, notebook string, step string, rows_in long, rows_out long, "
        "rows_dropped long, check_results string, passed boolean"
    )
    spark.createDataFrame([row], schema).write.format("delta").mode("append").saveAsTable(table("pipeline_run_log"))
    print(f"{notebook} / {step}: in={rows_in:,} out={rows_out:,} dropped={rows_dropped:,} checks={checks}")
    if failed:
        raise AssertionError(f"{notebook} / {step} failed checks: {failed}")
