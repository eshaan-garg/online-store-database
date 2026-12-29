# Gold: business-ready analytics

Views, exports and reports built for decisions. This folder holds only this note. **Do not move the files listed here:** the Excel workbook loads the CSVs by absolute file path, and the Python scripts expect them in `data_export/`.

## By business question

| Question | SQL view (live database) | CSV export (Excel and Power BI) |
|---|---|---|
| Profit trends | `vw_MonthlyRevenueByCategory`, `vw_ExecutiveKPIs` | `monthly_revenue.csv`, `orders_fact.csv` |
| Customer segments | `vw_CustomerCRMSegments` | `customers_crm.csv` |
| Unconverted wish-list leads | `vw_CustomerCRMSegments`, segment `Wish-List Lead - No Order` | `customers_crm.csv`, same `segment` value |
| Product sales and wish-list conversion | `vw_ProductPerformance` | `products_dim.csv` |

The views and `usp_ExecutiveKPIs_ByDateRange` are in [`../sql/analytics_views.sql`](../sql/analytics_views.sql). The CSVs are in [`../data_export/`](../data_export/).

## Reports

- [`../excel/OnlineStore_CRM_Analytics.xlsx`](../excel/OnlineStore_CRM_Analytics.xlsx)
- [`../powerbi/OnlineStore_BI_Dashboard.pbix`](../powerbi/OnlineStore_BI_Dashboard.pbix)
- [`../extra_reports.sql`](../extra_reports.sql) and the use case queries in [`../schema_and_data.sql`](../schema_and_data.sql), Part 3

## Validation

`python scripts/qa_validation.py` runs 33 checks (nulls, duplicate keys, invalid values, orphan foreign keys) on the four CSVs and writes [`../data_quality_report.md`](../data_quality_report.md). It does not compare the CSVs with the SQL views.

## Where the views and CSVs can differ

- The CSVs are built by Python from its own copy of the sample data, not exported from the views.
- `vw_CustomerCRMSegments` uses today's date for `At-Risk`. The CSV export uses a fixed date, 2026-12-18.
- Use case 11 in `schema_and_data.sql` treats a cancelled order as an order. The Gold view and CSV do not, so they can list more wish-list leads.

Previous layer: [`../silver/`](../silver/README.md)
