# Databricks medallion pipeline

A bronze, silver, gold pipeline on the Online Retail II dataset, written for Databricks Free Edition serverless compute. It is separate from the SQL Server store database in the rest of this repository and uses different data.

## Run it

1. Download Online Retail II from the [UCI repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and save the workbook as `raw/online_retail_II.xlsx`.
2. Convert it to CSV on your computer:

   ```bash
   pip install pandas openpyxl
   python scripts/convert_retail.py
   ```

3. In Databricks, import every `.py` file in this folder into one workspace folder (**Workspace > Import**). Keep the names: the notebooks load `_common` with `%run`.
4. Run `00_setup` on serverless compute.
5. Upload `raw/online_retail_ii.csv` to the volume `workspace.online_store.raw` (**Catalog > workspace > online_store > raw > Upload to this volume**).
6. Run `01_bronze`, `02_silver`, `03_gold` and `04_churn` in order.
7. Download the four files in `/Volumes/workspace/online_store/raw/export/` into `docs/data/`.

## Tables in `workspace.online_store`

| Layer | Tables |
|---|---|
| Bronze | `bronze_transactions` |
| Silver | `silver_sales`, `silver_cancellations`, `silver_rejects`, `silver_duplicates` |
| Gold | `gold_monthly_revenue`, `gold_customer_rfm`, `gold_cohort_retention`, `gold_at_risk_customers` |
| Log | `pipeline_run_log`: rows in, rows out, rows dropped and check results for each run |

## Exports

`monthly_revenue.csv`, `cohort_retention.csv`, `at_risk_customers.csv` and `metrics.json`.

## Definitions and limits

- **Net revenue and spend** = sales minus cancellations (`C` invoices with a price above 0). Monthly revenue shows gross, cancellations and net as separate columns.
- A cancellation counts on the date it was cancelled, not the date of the original sale. In a month or 365 day window it can therefore offset a sale made earlier, and net spend can be negative.
- For the churn features and the at-risk list, only cancellations inside the same 365 days are subtracted. Negative net spend counts as 0 in the log feature.
- Cancellations are not matched to their original orders. A cancelled order still counts as a purchase for churn, recency, frequency, item counts and cohort retention.
- Exact duplicate means all eight source columns match. A genuine repeated line on one invoice is removed too.
- Non-product stock codes (postage, manual adjustments and similar) stay in sales when price and quantity are positive.
- Sales with no customer ID count toward revenue but not toward customer, cohort or churn results.
- Churn is tested on one cutoff (2011-09-10). The result may differ in another season.
- A customer can appear at more than one training cutoff.
- **At risk** means the top 20% of customers by churn score at the test cutoff. The exported list is the 20 of those with the highest net spend, leaving out net spend of 0 or less. It is a backtest, not a list of who is at risk today.
- `metrics.json` compares the churn rate in that 20% with the rate for all customers and for the same number picked by recency alone. These rates cover the whole 20%, including customers left out of the list. Recency ties at the boundary are averaged.

## Data citation

Chen, Daqing. *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
