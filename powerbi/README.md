# Power BI Dashboard

Save your `.pbix` file in this folder (e.g. `Online_Store_Dashboard.pbix`).

Build it from the CSVs in [`data_export/`](../data_export/):

1. `Home` > `Get Data` > `Folder`, point at `data_export/` and `Combine & Transform`,
   or `Get Data` > `Text/CSV` once per file.
2. In `Model` view, create relationships:
   - `orders_fact[customer_id]` -> `customers_crm[customer_id]` (many-to-one)
   - `orders_fact[product_id]` -> `products_dim[product_id]` (many-to-one)
3. Suggested visuals:
   - KPI cards for Total Revenue, Total Profit, Total Orders, AOV, Repeat Rate
     (matches `vw_ExecutiveKPIs` in [`sql/analytics_views.sql`](../sql/analytics_views.sql))
   - Line/column chart of `monthly_revenue.csv` (revenue & profit by month, split by category)
   - Donut/bar chart of `customers_crm[segment]` counts
   - Table of `products_dim.csv` sorted by `units_sold`, with `wishlist_conversion_rate_pct`

See the main [README](../README.md#opening-the-excel-workbook--power-bi-dashboard)
for the full walkthrough.
