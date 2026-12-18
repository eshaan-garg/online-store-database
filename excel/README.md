# Excel Workbook

Save your `.xlsx` workbook in this folder (e.g. `Online_Store_Dashboard.xlsx`).

Build it from the CSVs in [`data_export/`](../data_export/):

1. `Data` tab > `Get Data` > `From File` > `From Folder`, point at `data_export/`
   (or import each CSV individually with `From Text/CSV`).
2. Load `customers_crm.csv`, `orders_fact.csv`, `products_dim.csv`, and
   `monthly_revenue.csv` as separate queries, then load them to the Data Model.
3. In the Data Model, relate:
   - `orders_fact[customer_id]` -> `customers_crm[customer_id]`
   - `orders_fact[product_id]` -> `products_dim[product_id]`
4. Build PivotTables/PivotCharts off the model for revenue by category,
   CRM segment counts, and top products.

See the main [README](../README.md#opening-the-excel-workbook--power-bi-dashboard)
for the full walkthrough.
