# Databricks notebook source
# MAGIC %md
# MAGIC # 00 Setup
# MAGIC Creates the schema and the volume. After it runs, upload `online_retail_ii.csv` to the volume.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE SCHEMA IF NOT EXISTS workspace.online_store;
# MAGIC CREATE VOLUME IF NOT EXISTS workspace.online_store.raw;

# COMMAND ----------

# MAGIC %run ./_common

# COMMAND ----------

volumes = [r["volume_name"] for r in spark.sql(f"SHOW VOLUMES IN {SCHEMA}").collect()]
log_run("00_setup", "create schema and volume", 0, 0, 0, {"volume_raw_exists": "raw" in volumes})
print(f"Upload the CSV to: {CSV_PATH}")
