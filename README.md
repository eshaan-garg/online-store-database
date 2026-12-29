# Online Store: Data Analytics, CRM & BI Portfolio

A SQL Server database for a small online store, extended into an analytics, CRM and BI portfolio project, plus a Databricks pipeline on a public retail dataset.

## Who Built What

**Original class project (two people).** Itgel Enkhbayar and Eshaan Garg (Group 2 CB), INFO 330 at the University of Washington: the SQL Server database, its test data and queries, the ER diagram and the written report.

**Solo extension (Eshaan Garg).** Added afterwards: the analytics views, CSV exports, data quality checks, Excel workbook, Power BI dashboard, and the Databricks pipeline and web dashboard below.

## Databricks Pipeline and Web Dashboard (solo extension)

This part uses a different dataset from the store database: UCI *Online Retail II*, a real UK online retailer.

**What runs as a real pipeline:** bronze (raw load), silver (cleaning and splitting), gold (revenue, customers and cohorts) and the churn model, as PySpark notebooks writing Delta tables on Databricks serverless. The store database's `bronze/`, `silver/` and `gold/` folders further down are still a documentation convention, not a pipeline.

![Databricks job with bronze, silver, gold and churn tasks succeeded](docs/databricks_job.png)

- [How to run the pipeline](databricks/README.md)
- Dashboard: [`docs/index.html`](docs/index.html). It reads the exports in `docs/data/`, so serve it over HTTP: `python -m http.server 8000 --directory docs`, then open <http://localhost:8000>.

### Model result

Logistic regression against ranking by days since last purchase, tested on the 2011-09-10 cutoff (from [`docs/data/metrics.json`](docs/data/metrics.json)):

| Measure | Logistic regression | Recency only |
|---|---|---|
| AUC | 0.768 | 0.708 |
| Average precision | 0.729 | 0.661 |
| Churn rate in the top 20% by score | 76.9% | 71.4% |

The churn rate across all tested customers is 49.3%.

### Model limits

- **One test period.** A single cutoff, so there is no estimate of how much these results vary. Its 90 day window runs into the holiday season.
- **Scores may not be accurate probabilities.** Calibration was not checked, and the churn rate was 65.5% in training but 49.3% in the test.
- **The exported list is a backtest of the model, not a finished outreach list.** Each of the 20 customers bought only once in the year before the cutoff and had been quiet for over 9 months.
- **No tuning.** Six features, one model type, default settings.
- **Cancellations are not matched to orders.** A cancelled order still counts as a purchase for churn and recency.
- **Customers without an ID are left out** of the model and cohorts.
- **It does not describe the class project's store.** The model was trained on another retailer's data.

## Power BI Dashboard Preview

![Power BI Dashboard](docs/powerbi_dashboard.png)

## Quick Links

- **Excel CRM & Analytics Workbook:** [`excel/OnlineStore_CRM_Analytics.xlsx`](excel/OnlineStore_CRM_Analytics.xlsx) (PivotTables, `XLOOKUP` CRM lookups, month slicer, and QA summary tab)
- **Power BI Dashboard:** [`powerbi/OnlineStore_BI_Dashboard.pbix`](powerbi/OnlineStore_BI_Dashboard.pbix) (KPI cards, revenue/profit trends, category bar chart, and CRM leads table)
- **Data Quality Report:** [`data_quality_report.md`](data_quality_report.md) (33/33 automated validation checks passing)
- **ER Diagram & Original Report:** [`docs/er-diagram.png`](docs/er-diagram.png) | [`docs/INFO_330_Project_1_report.pdf`](docs/INFO_330_Project_1_report.pdf)

## Business Problem

Online stores generate two kinds of data that usually live in separate systems: **transactional data** (orders, payments, shipments) and **customer/CRM data** (wish lists, reviews, contact info). Kept apart, neither tells the full story: finance can see revenue but not who is about to churn; marketing can see wish lists but not who already bought. This project unifies both in one normalized schema, then layers BI views and CRM segmentation on top so a single data model can answer:

- How much are we making, and is it profitable? (`vw_ExecutiveKPIs`, `vw_MonthlyRevenueByCategory`)
- Which customers are high-value, at-risk, or warm leads who never converted? (`vw_CustomerCRMSegments`)
- Which products sell, and which just sit on wish lists? (`vw_ProductPerformance`)

## Schema & SQL Highlights

- **11 tables in third normal form:** Customer, Address, Category, Product, OrderStatus, Orders, OrderItem, Payment, Shipment, WishListItem, Review
- **2 associative tables** (`OrderItem`, `WishListItem`) resolve the many-to-many relationships between Orders/Product and Customer/Product
- Price and cost are copied into `OrderItem` at the time of sale, so past orders and profit calculations stay correct even after a product's price changes
- CHECK constraints, a UNIQUE email, and 6 indexes for the most common lookups (product search, orders by customer/date, best sellers)
- A parameterized stored procedure (`usp_ExecutiveKPIs_ByDateRange`) for ad-hoc date-range KPI requests
- 4 analytics views purpose-built for BI tools

![ER diagram](docs/er-diagram.png)

## Medallion Architecture (Bronze / Silver / Gold)

The project's layers follow the medallion pattern. The `bronze/`, `silver/` and `gold/` folders are maps: each has a README, and the files themselves stay in place so that existing paths keep working.

| Layer | What lives there |
|---|---|
| [Bronze](bronze/README.md) (raw) | Sample rows in the `INSERT` statements of `schema_and_data.sql`, plus a Python copy in `export_or_generate_csvs.py` |
| [Silver](silver/README.md) (cleaned, 3NF) | The 11 constrained SQL Server tables |
| [Gold](gold/README.md) (business-ready) | Analytics views, the four CSV exports, the Excel workbook and the Power BI dashboard |

The data flows along two parallel paths:

```
SQL:     INSERT statements  ->  3NF tables + constraints  ->  analytics views
Python:  copied source data ->  pandas joins and metrics  ->  CSV exports  ->  QA checks, Excel, Power BI
```

The 33 Python QA checks run on the Gold CSVs, not on the Silver tables, which rely on database constraints.

In enterprise analytics engineering, Bronze is the landing zone for source data, Silver is the conformed model (often a `staging` layer in dbt) and Gold is the set of data marts that BI tools read. Here the layers are a documentation convention: for the store database there is no ingestion job or orchestration, and the Python path does not pass through the database.

## Repository Layout

| Path | What it is |
|---|---|
| `schema_and_data.sql` | Creates the tables and indexes, loads test data, and includes the 11 original use case queries |
| `extra_reports.sql` | 5 extra report queries: payment methods, category sales, top customers, unsold products, carrier speed |
| `sql/analytics_views.sql` | BI/CRM analytics views: `vw_ExecutiveKPIs`, `vw_MonthlyRevenueByCategory`, `vw_CustomerCRMSegments`, `vw_ProductPerformance`, plus `usp_ExecutiveKPIs_ByDateRange` |
| `data_export/export_or_generate_csvs.py` | Generates 4 CSVs that mirror the database for Excel and Power BI without a live SQL Server connection |
| `data_export/*.csv` | Generated CSV exports: `customers_crm.csv`, `orders_fact.csv`, `products_dim.csv`, `monthly_revenue.csv` |
| `scripts/qa_validation.py` | Automated data quality checks (nulls, duplicate IDs, negative values, orphan foreign keys) over the CSV exports |
| `data_quality_report.md` | Latest output of `qa_validation.py` (33/33 checks passing) |
| `excel/OnlineStore_CRM_Analytics.xlsx` | Interactive Excel workbook with `CRM_Lookup` (`XLOOKUP`), `QA_Summary`, and `Pivot_Dashboard` |
| `powerbi/OnlineStore_BI_Dashboard.pbix` | Power BI dashboard built on the 4 CSVs with star-schema relationships |
| `docs/powerbi_dashboard.png` | Screenshot preview of the Power BI dashboard |
| `docs/INFO_330_Project_1_report.pdf` | The original written project report |
| `docs/er-diagram.png` | The ER diagram |
| `scripts/convert_retail.py` | Converts the Online Retail II workbook to CSV |
| `databricks/` | Bronze, silver, gold and churn notebooks |
| `docs/index.html`, `style.css`, `app.js` | Web dashboard |
| `docs/data/` | Exports from the Databricks pipeline |

## Key Business Insights

- **Revenue & profit trend:** Across August–November 2026, total revenue reached **$1.45K** with **$898.60** in profit, peaking in **October (Month 10)** before normalizing in November.
- **Best/worst performing category:** **Electronics** leads overall revenue, followed by Home & Kitchen and Clothing; **Books** and **Sports** generate lower total volume.
- **CRM segment breakdown:** Out of 10 customers, **2 are VIP** (Emma Nguyen, Olivia Kim), **6 are Active**, and **2 are Wish-List Leads with zero completed orders** (Ethan Lee and Jacob Wilson).
- **High wish-list interest, low conversion:** **Jacob Wilson** has 3 wish-list items and 0 completed orders, representing the clearest immediate outreach opportunity; **Soccer Ball** and **Wireless Earbuds** also show wish-list interest without full conversion.
- **Recommended actions:** Launch targeted discount or reminder emails to the 2 Wish-List Leads (`Wish-List Lead - No Order`) and bundle popular Electronics items with high-margin accessories to lift repeat order value.

## How to Run the SQL

1. Open `schema_and_data.sql` in a SQL Server client such as VS Code with the SQL Server (mssql) extension
2. Connect to a SQL Server or Azure SQL database that you own
3. Run the file (it drops and recreates the tables, so do not run it on a database with other data)
4. Run `extra_reports.sql` and `sql/analytics_views.sql` for the extra reports and BI/CRM views

## Generating the CSVs & QA Report

No live database connection is required for this part; the Python scripts contain the same sample data as `schema_and_data.sql`.

```bash
cd data_export
pip install -r requirements.txt
python export_or_generate_csvs.py   # writes the 4 CSVs into data_export/

cd ../scripts
python qa_validation.py              # writes data_quality_report.md to the project root
```

## Tech

SQL Server, T-SQL, Python (pandas, scikit-learn), Databricks, PySpark, Delta Lake, HTML, CSS, JavaScript, Microsoft Excel (PivotTables, XLOOKUP, Slicers), Power BI, VS Code