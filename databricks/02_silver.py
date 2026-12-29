# Databricks notebook source
# MAGIC %md
# MAGIC # 02 Silver
# MAGIC Every bronze row ends up in exactly one table, checked in this order:
# MAGIC 1. `silver_duplicates`: a repeat of a row with the same values in all eight source columns
# MAGIC 2. `silver_cancellations`: invoice starts with `C`
# MAGIC 3. `silver_rejects`: missing or unreadable values, or price or quantity of 0 or less
# MAGIC 4. `silver_sales`: everything else, including sales with no customer ID (flagged)

# COMMAND ----------

# MAGIC %run ./_common

# COMMAND ----------

from pyspark.sql import Window
from pyspark.sql import functions as F

SOURCE_COLUMNS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]

bronze = spark.table(table("bronze_transactions"))

# Duplicates are found on the raw strings, before any type conversion.
numbered = bronze.withColumn("copy_number", F.row_number().over(Window.partitionBy(*SOURCE_COLUMNS).orderBy("loaded_at")))

typed = numbered.select(
    "invoice",
    "stock_code",
    "description",
    F.expr("try_cast(quantity AS INT)").alias("quantity"),
    F.expr("try_cast(invoice_date AS TIMESTAMP)").alias("invoice_ts"),
    F.expr("try_cast(price AS DECIMAL(18,4))").alias("price"),
    # Customer IDs look like 13085.0
    F.expr("try_cast(try_cast(customer_id AS DOUBLE) AS BIGINT)").alias("customer_id"),
    F.col("customer_id").alias("customer_id_raw"),
    "country",
    "loaded_at",
    "source_file",
    "copy_number",
)

is_duplicate = F.col("copy_number") > 1
is_cancellation = F.coalesce(F.col("invoice").startswith("C"), F.lit(False))

# concat_ws skips the conditions that do not apply (they are null).
reject_reason = F.concat_ws(
    "; ",
    F.when(F.col("invoice").isNull(), "missing invoice"),
    F.when(F.col("invoice_ts").isNull(), "unreadable invoice date"),
    F.when(F.col("quantity").isNull(), "unreadable quantity"),
    F.when(F.col("price").isNull(), "unreadable price"),
    F.when(F.col("quantity") <= 0, "quantity <= 0"),
    F.when(F.col("price") <= 0, "price <= 0"),
)
classified = typed.withColumn("reject_reason", reject_reason)

duplicates = classified.filter(is_duplicate).withColumn("reason", F.lit("exact duplicate"))
unique = classified.filter(~is_duplicate)
cancellations = unique.filter(is_cancellation).withColumn("reason", F.lit("invoice starts with C"))
others = unique.filter(~is_cancellation)
rejects = others.filter(F.col("reject_reason") != "").withColumn("reason", F.col("reject_reason"))
sales = (
    others.filter(F.col("reject_reason") == "")
    .withColumn("has_customer_id", F.col("customer_id").isNotNull())
    .withColumn("invoice_date", F.to_date("invoice_ts"))
    .withColumn("line_amount", (F.col("quantity") * F.col("price")).cast("DECIMAL(18,4)"))
)

helpers = ["copy_number", "reject_reason"]
save(sales.drop(*helpers, "customer_id_raw"), "silver_sales")
save(cancellations.drop(*helpers), "silver_cancellations")
save(rejects.drop(*helpers), "silver_rejects")
save(duplicates.drop(*helpers), "silver_duplicates")

# COMMAND ----------

bronze_rows = bronze.count()
counts = {
    name: spark.table(table(f"silver_{name}")).count()
    for name in ["sales", "cancellations", "rejects", "duplicates"]
}
print(counts)

# A customer ID that was present but could not be converted would be silently lost.
lost_ids = typed.filter(F.col("customer_id_raw").isNotNull() & F.col("customer_id").isNull()).count()

log_run(
    "02_silver", "clean and split",
    bronze_rows, counts["sales"], bronze_rows - counts["sales"],
    {
        "bronze_equals_sales_cancellations_rejects_duplicates": bronze_rows == sum(counts.values()),
        "all_customer_ids_converted": lost_ids == 0,
    },
)

# COMMAND ----------

display(spark.sql(f"SELECT reason, COUNT(*) AS line_count FROM {table('silver_rejects')} GROUP BY reason ORDER BY line_count DESC"))
