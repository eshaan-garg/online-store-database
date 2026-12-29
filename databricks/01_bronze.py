# Databricks notebook source
# MAGIC %md
# MAGIC # 01 Bronze
# MAGIC Loads the CSV unchanged, every source column as a string, plus load time and source file.
# MAGIC Column names are changed to snake_case because Delta does not allow the space in `Customer ID`.

# COMMAND ----------

# MAGIC %run ./_common

# COMMAND ----------

from pyspark.sql import functions as F

# Row count printed by scripts/convert_retail.py for the UCI workbook.
EXPECTED_ROWS = 1_067_371

SOURCE_HEADER = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]
COLUMNS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]

raw = (
    spark.read.format("csv")
    .option("header", "true")
    .option("inferSchema", "false")
    .option("encoding", "UTF-8")
    # Descriptions contain quotes (doubled inside quoted fields) and may contain line breaks.
    .option("multiLine", "true")
    .option("quote", '"')
    .option("escape", '"')
    .load(CSV_PATH)
)
assert raw.columns == SOURCE_HEADER, f"Unexpected header: {raw.columns}"

bronze = raw.select(
    *[F.col(f"`{old}`").alias(new) for old, new in zip(SOURCE_HEADER, COLUMNS)],
    F.current_timestamp().alias("loaded_at"),
    F.col("_metadata.file_path").alias("source_file"),
)
save(bronze, "bronze_transactions")

# COMMAND ----------

loaded = spark.table(table("bronze_transactions"))
rows = loaded.count()
# A broken parse shifts fields, so invoice numbers stop looking like invoice numbers.
bad_invoices = loaded.filter(F.col("invoice").isNull() | ~F.col("invoice").rlike("^[A-Z]?[0-9]+$")).count()

log_run(
    "01_bronze", "load csv", rows, rows, 0,
    {"row_count_matches_converter": rows == EXPECTED_ROWS, "invoice_format_ok": bad_invoices == 0},
)
