# Databricks notebook source
# MAGIC %md
# MAGIC # 03 Gold
# MAGIC Monthly revenue, customer recency/frequency/spend, and monthly cohort retention.
# MAGIC Net = gross sales minus cancellations. A cancellation counts in the month it was cancelled.

# COMMAND ----------

# MAGIC %run ./_common

# COMMAND ----------

SALES = table("silver_sales")
cancelled_amounts().createOrReplaceTempView("cancelled")

# The last month in the data may be incomplete, so it is flagged.
monthly = spark.sql(f"""
    WITH bounds AS (SELECT MAX(invoice_date) AS last_date FROM {SALES}),
    sold AS (
        SELECT date_format(invoice_date, 'yyyy-MM') AS month,
               SUM(line_amount)                     AS gross,
               COUNT(DISTINCT invoice)              AS orders,
               COUNT(DISTINCT customer_id)          AS identified_customers,
               SUM(CASE WHEN has_customer_id THEN 0 ELSE line_amount END) AS gross_without_customer_id
        FROM {SALES}
        GROUP BY date_format(invoice_date, 'yyyy-MM')
    ),
    returned AS (
        SELECT date_format(invoice_date, 'yyyy-MM') AS month, SUM(amount) AS amount
        FROM cancelled
        GROUP BY date_format(invoice_date, 'yyyy-MM')
    )
    SELECT s.month,
           CAST(s.gross AS DECIMAL(18,2))                                 AS gross_revenue,
           CAST(COALESCE(r.amount, 0) AS DECIMAL(18,2))                   AS cancellations,
           CAST(s.gross AS DECIMAL(18,2))
             - CAST(COALESCE(r.amount, 0) AS DECIMAL(18,2))               AS net_revenue,
           s.orders,
           s.identified_customers,
           CAST(s.gross_without_customer_id AS DECIMAL(18,2))             AS gross_revenue_without_customer_id,
           s.month = date_format(b.last_date, 'yyyy-MM')
             AND b.last_date < last_day(b.last_date)                      AS is_partial_month
    FROM sold AS s
    LEFT JOIN returned AS r ON r.month = s.month
    CROSS JOIN bounds AS b
""")
save(monthly, "gold_monthly_revenue")

# COMMAND ----------

# Recency is counted back from the last sale date in the data, not from today.
# Customers need at least one sale. Net spend can be zero or negative.
rfm = spark.sql(f"""
    WITH bounds AS (SELECT MAX(invoice_date) AS last_date FROM {SALES}),
    sold AS (
        SELECT customer_id,
               MAX(invoice_date)       AS last_purchase,
               COUNT(DISTINCT invoice) AS frequency,
               SUM(line_amount)        AS gross
        FROM {SALES}
        WHERE has_customer_id
        GROUP BY customer_id
    ),
    returned AS (
        SELECT customer_id, SUM(amount) AS amount FROM cancelled GROUP BY customer_id
    )
    SELECT s.customer_id,
           datediff(b.last_date, s.last_purchase)                          AS recency_days,
           s.frequency,
           CAST(s.gross AS DECIMAL(18,2))                                  AS gross_spend,
           CAST(COALESCE(r.amount, 0) AS DECIMAL(18,2))                    AS cancellations,
           CAST(s.gross - COALESCE(r.amount, 0) AS DECIMAL(18,2))          AS net_spend
    FROM sold AS s
    LEFT JOIN returned AS r ON r.customer_id = s.customer_id
    CROSS JOIN bounds AS b
""")
save(rfm, "gold_customer_rfm")

# COMMAND ----------

# A cohort is the month of a customer's first sale in this data. The data starts in
# December 2009, so that cohort also holds customers who were already buying before then.
retention = spark.sql(f"""
    WITH activity AS (
        SELECT DISTINCT customer_id, CAST(date_trunc('MONTH', invoice_date) AS DATE) AS active_month
        FROM {SALES}
        WHERE has_customer_id
    ),
    firsts AS (
        SELECT customer_id, MIN(active_month) AS cohort_month FROM activity GROUP BY customer_id
    ),
    sizes AS (
        SELECT cohort_month, COUNT(*) AS cohort_size FROM firsts GROUP BY cohort_month
    ),
    bounds AS (
        SELECT MAX(invoice_date) AS last_date FROM {SALES}
    ),
    grid AS (
        -- every month from the cohort month to the end of the data, so empty months show as 0
        SELECT z.cohort_month, z.cohort_size, b.last_date,
               explode(sequence(0, CAST(months_between(date_trunc('MONTH', b.last_date), z.cohort_month) AS INT))) AS month_number
        FROM sizes AS z CROSS JOIN bounds AS b
    ),
    active AS (
        SELECT f.cohort_month,
               CAST(months_between(a.active_month, f.cohort_month) AS INT) AS month_number,
               COUNT(*) AS active_customers
        FROM activity AS a JOIN firsts AS f USING (customer_id)
        GROUP BY ALL
    )
    SELECT date_format(g.cohort_month, 'yyyy-MM')              AS cohort_month,
           g.month_number,
           g.cohort_size,
           COALESCE(a.active_customers, 0)                     AS active_customers,
           ROUND(COALESCE(a.active_customers, 0) / g.cohort_size, 4) AS retention_rate,
           add_months(g.cohort_month, g.month_number) = CAST(date_trunc('MONTH', g.last_date) AS DATE)
             AND g.last_date < last_day(g.last_date)           AS is_partial_month
    FROM grid AS g
    LEFT JOIN active AS a ON a.cohort_month = g.cohort_month AND a.month_number = g.month_number
""")
save(retention, "gold_cohort_retention")

# COMMAND ----------

from pyspark.sql import functions as F

sales = spark.table(SALES)
sales_rows = sales.count()
unidentified = sales.filter(~F.col("has_customer_id")).count()

monthly_out = spark.table(table("gold_monthly_revenue"))
rfm_out = spark.table(table("gold_customer_rfm"))
retention_out = spark.table(table("gold_cohort_retention"))

# Each month is rounded to cents, so allow one cent per month of difference.
def total(df, column):
    return float(df.agg(F.sum(column)).first()[0] or 0)


allowed_gap = 0.01 * monthly_out.count()
gross_gap = abs(total(monthly_out, "gross_revenue") - total(sales, "line_amount"))
cancelled_gap = abs(total(monthly_out, "cancellations") - total(cancelled_amounts(), "amount"))
log_run(
    "03_gold", "monthly revenue", sales_rows, monthly_out.count(), 0,
    {
        "gross_matches_silver_sales": gross_gap <= allowed_gap,
        # Fails if a month had cancellations but no sales, which would drop them.
        "cancellations_match_silver": cancelled_gap <= allowed_gap,
        "net_equals_gross_minus_cancellations":
            monthly_out.filter("net_revenue <> gross_revenue - cancellations").count() == 0,
    },
)

customers = sales.filter("has_customer_id").select("customer_id").distinct().count()
log_run(
    "03_gold", "customer rfm", sales_rows, rfm_out.count(), unidentified,
    {"one_row_per_customer": rfm_out.count() == customers},
)

log_run(
    "03_gold", "cohort retention", sales_rows, retention_out.count(), unidentified,
    {
        "month_0_is_complete": retention_out.filter("month_number = 0 AND active_customers <> cohort_size").count() == 0,
        "rates_between_0_and_1": retention_out.filter("retention_rate < 0 OR retention_rate > 1").count() == 0,
        "cohorts_cover_all_customers": retention_out.filter("month_number = 0").agg(F.sum("cohort_size")).first()[0] == customers,
    },
)
