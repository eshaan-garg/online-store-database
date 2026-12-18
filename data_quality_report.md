# Data Quality Report

Generated: 2026-12-18 13:51
Source: `data_export/` CSVs

**33/33 checks passed.**

| Check | Result | Detail |
|---|---|---|
| Null check: customers_crm.csv / customer_id | PASS | no missing values |
| Null check: customers_crm.csv / first_name | PASS | no missing values |
| Null check: customers_crm.csv / last_name | PASS | no missing values |
| Null check: customers_crm.csv / email | PASS | no missing values |
| Null check: customers_crm.csv / segment | PASS | no missing values |
| Null check: orders_fact.csv / order_id | PASS | no missing values |
| Null check: orders_fact.csv / customer_id | PASS | no missing values |
| Null check: orders_fact.csv / product_id | PASS | no missing values |
| Null check: orders_fact.csv / quantity | PASS | no missing values |
| Null check: orders_fact.csv / unit_price | PASS | no missing values |
| Null check: orders_fact.csv / unit_cost | PASS | no missing values |
| Null check: products_dim.csv / product_id | PASS | no missing values |
| Null check: products_dim.csv / product_name | PASS | no missing values |
| Null check: products_dim.csv / category | PASS | no missing values |
| Null check: products_dim.csv / current_price | PASS | no missing values |
| Null check: products_dim.csv / unit_cost | PASS | no missing values |
| Null check: monthly_revenue.csv / year | PASS | no missing values |
| Null check: monthly_revenue.csv / month | PASS | no missing values |
| Null check: monthly_revenue.csv / category | PASS | no missing values |
| Null check: monthly_revenue.csv / units_sold | PASS | no missing values |
| Null check: monthly_revenue.csv / revenue | PASS | no missing values |
| Duplicate IDs: customers_crm.csv / customer_id | PASS | no duplicates |
| Duplicate IDs: products_dim.csv / product_id | PASS | no duplicates |
| Duplicate IDs: orders_fact.csv / (order_id, product_id) | PASS | no duplicates |
| Duplicate IDs: monthly_revenue.csv / (year, month, category) | PASS | no duplicates |
| Negative/invalid value check: orders_fact.csv / quantity | PASS | all valid |
| Negative/invalid value check: orders_fact.csv / unit_price | PASS | all valid |
| Negative/invalid value check: orders_fact.csv / unit_cost | PASS | all valid |
| Negative/invalid value check: products_dim.csv / current_price | PASS | all valid |
| Negative/invalid value check: products_dim.csv / unit_cost | PASS | all valid |
| Negative/invalid value check: products_dim.csv / stock_qty | PASS | all valid |
| Orphan FK: orders_fact.customer_id -> customers_crm.customer_id | PASS | no orphans |
| Orphan FK: orders_fact.product_id -> products_dim.product_id | PASS | no orphans |

No data quality issues found.
