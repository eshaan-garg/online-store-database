# Databricks notebook source
# MAGIC %md
# MAGIC # 04 Churn
# MAGIC For a cutoff date D:
# MAGIC - **Who:** customers with at least one sale in the 365 days ending on D (D included)
# MAGIC - **Features:** only those 365 days
# MAGIC - **Churned:** no sale from the day after D through D + 90
# MAGIC - **Spend:** net, meaning sales minus cancellations dated inside the same 365 days
# MAGIC - **At risk:** the top 20% of customers by churn score at the test cutoff
# MAGIC
# MAGIC Train on 2010-12-10, 2011-03-10 and 2011-06-10. Test on 2011-09-10, whose 90 days end on the
# MAGIC last day of the data. Logistic regression on log features is compared with ranking by recency alone.

# COMMAND ----------

# MAGIC %run ./_common

# COMMAND ----------

import json
import math
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd
from pyspark.sql import functions as F
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TRAIN_CUTOFFS = [date(2010, 12, 10), date(2011, 3, 10), date(2011, 6, 10)]
TEST_CUTOFF = date(2011, 9, 10)
FEATURE_DAYS = 365
CHURN_DAYS = 90
AT_RISK_SHARE = 0.2
FEATURES = ["recency_days", "frequency", "net_spend", "items", "distinct_products", "tenure_days"]

sales = spark.table(table("silver_sales"))
identified = sales.filter("has_customer_id")
cancelled = cancelled_amounts()
first_date, last_date = sales.agg(F.min("invoice_date"), F.max("invoice_date")).first()

# COMMAND ----------


def snapshot(cutoff):
    """One row per customer: features up to the cutoff and the label after it."""
    start = cutoff - timedelta(days=FEATURE_DAYS)  # excluded
    end = cutoff + timedelta(days=CHURN_DAYS)      # included
    assert first_date <= start + timedelta(days=1), f"Not enough history before {cutoff}"
    assert last_date >= end, f"Not enough data after {cutoff}"

    in_window = (F.col("invoice_date") > F.lit(start)) & (F.col("invoice_date") <= F.lit(cutoff))
    returns = cancelled.filter(in_window).groupBy("customer_id").agg(F.sum("amount").alias("cancelled_spend"))
    features = (
        identified.filter(in_window)
        .groupBy("customer_id")
        .agg(
            F.datediff(F.lit(cutoff), F.max("invoice_date")).alias("recency_days"),
            F.countDistinct("invoice").alias("frequency"),
            F.sum("line_amount").alias("gross_spend"),
            F.sum("quantity").alias("items"),
            F.countDistinct("stock_code").alias("distinct_products"),
            F.datediff(F.lit(cutoff), F.min("invoice_date")).alias("tenure_days"),
        )
        .join(returns, "customer_id", "left")
        .fillna(0, subset=["cancelled_spend"])
        .withColumn("net_spend", (F.col("gross_spend") - F.col("cancelled_spend")).cast("double"))
        .withColumn("gross_spend", F.col("gross_spend").cast("double"))
        .withColumn("cancelled_spend", F.col("cancelled_spend").cast("double"))
    )
    returned = (
        identified.filter((F.col("invoice_date") > F.lit(cutoff)) & (F.col("invoice_date") <= F.lit(end)))
        .select("customer_id")
        .distinct()
        .withColumn("returned", F.lit(1))
    )
    frame = (
        features.join(returned, "customer_id", "left")
        .withColumn("churned", F.when(F.col("returned").isNull(), 1).otherwise(0))
        .drop("returned")
        .toPandas()
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    frame["cutoff"] = cutoff.isoformat()
    return frame


train = pd.concat([snapshot(c) for c in TRAIN_CUTOFFS], ignore_index=True)
test = snapshot(TEST_CUTOFF)

# COMMAND ----------

def log_features(frame):
    # Net spend is negative when cancellations exceed sales in the window. The log needs
    # values of 0 or more, so those count as 0 here. All other features are never negative.
    return np.log1p(frame[FEATURES].astype(float).clip(lower=0))


model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
model.fit(log_features(train), train["churned"])
test["churn_probability"] = model.predict_proba(log_features(test))[:, 1]


def evaluate(scores):
    return {
        "auc": float(roc_auc_score(test["churned"], scores)),
        "average_precision": float(average_precision_score(test["churned"], scores)),
        "churn_rate": float(test["churned"].mean()),
    }


at_risk_count = math.ceil(AT_RISK_SHARE * len(test))


def top_churn_rate(scores):
    """Churn rate among the at_risk_count highest scores.

    Customers tied on the last score fill the remaining places at their group's average,
    so the result does not depend on sort order. Recency in days has many ties.
    """
    boundary = scores.sort_values(ascending=False).iloc[at_risk_count - 1]
    above = scores > boundary
    tied = scores == boundary
    places_left = at_risk_count - above.sum()
    return float((test.loc[above, "churned"].sum() + places_left * test.loc[tied, "churned"].mean()) / at_risk_count)


model_scores = evaluate(test["churn_probability"])
# Baseline: the longer since the last purchase, the higher the risk. Nothing is fitted.
baseline_scores = evaluate(test["recency_days"])

metrics = {
    "train_cutoffs": [c.isoformat() for c in TRAIN_CUTOFFS],
    "test_cutoff": TEST_CUTOFF.isoformat(),
    "feature_days": FEATURE_DAYS,
    "churn_days": CHURN_DAYS,
    "features": FEATURES,
    "train_rows": int(len(train)),
    "train_churn_rate": float(train["churned"].mean()),
    "test_rows": int(len(test)),
    "at_risk_share": AT_RISK_SHARE,
    "at_risk_count": at_risk_count,
    "churn_rate_all_customers": float(test["churned"].mean()),
    "churn_rate_at_risk_model": top_churn_rate(test["churn_probability"]),
    "churn_rate_at_risk_recency_baseline": top_churn_rate(test["recency_days"]),
    "logistic_regression": model_scores,
    "recency_baseline": baseline_scores,
}
print(json.dumps(metrics, indent=2))

# COMMAND ----------

# At risk = top 20% by churn score at the test cutoff. From that group, leave out customers
# with net spend of 0 or less, then take the 20 with the highest net spend.
top_group = test.sort_values(["churn_probability", "customer_id"], ascending=[False, True]).head(at_risk_count)
at_risk = (
    top_group[top_group["net_spend"] > 0]
    .sort_values(["net_spend", "customer_id"], ascending=[False, True])
    .head(20)
    .reset_index(drop=True)
)
at_risk.insert(0, "rank", at_risk.index + 1)
at_risk = at_risk.rename(columns={"cancelled_spend": "cancellations", "churned": "actually_churned"})
at_risk = at_risk[[
    "rank", "customer_id", "churn_probability", "gross_spend", "cancellations", "net_spend",
    "recency_days", "frequency", "actually_churned",
]]
money = ["gross_spend", "cancellations", "net_spend"]
at_risk[money] = at_risk[money].round(2)
save(spark.createDataFrame(at_risk), "gold_at_risk_customers")

# COMMAND ----------

os.makedirs(EXPORT_DIR, exist_ok=True)

exports = {
    "monthly_revenue.csv": spark.table(table("gold_monthly_revenue")).orderBy("month").toPandas(),
    "cohort_retention.csv": spark.table(table("gold_cohort_retention")).orderBy("cohort_month", "month_number").toPandas(),
    "at_risk_customers.csv": at_risk,
}
for filename, frame in exports.items():
    frame.to_csv(f"{EXPORT_DIR}/{filename}", index=False)

with open(f"{EXPORT_DIR}/metrics.json", "w", encoding="utf-8") as handle:
    json.dump(metrics, handle, indent=2)

# COMMAND ----------

identified_rows = identified.count()
sales_rows = sales.count()
log_run(
    "04_churn", "train, test and export", sales_rows, len(test), sales_rows - identified_rows,
    {
        "train_labels_end_before_test_cutoff": max(TRAIN_CUTOFFS) + timedelta(days=CHURN_DAYS) < TEST_CUTOFF,
        "one_row_per_test_customer": test["customer_id"].is_unique,
        "both_classes_in_test": test["churned"].nunique() == 2,
        "exports_written": all(os.path.exists(f"{EXPORT_DIR}/{n}") for n in [*exports, "metrics.json"]),
    },
)
