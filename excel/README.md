# Excel Workbook

[`OnlineStore_CRM_Analytics.xlsx`](OnlineStore_CRM_Analytics.xlsx) is the CRM and analytics workbook, built on the four CSVs in [`data_export/`](../data_export/).

| Sheet | What it shows |
|---|---|
| `customers_crm`, `orders_fact`, `products_dim`, `monthly_revenue` | The CSVs, loaded with Power Query |
| `Pivot_Dashboard` | Revenue and profit by category, with a month slicer |
| `CRM_Lookup` | Order lines with each customer's segment and product category, matched with `XLOOKUP` |
| `QA_Summary` | Formula checks: missing customer IDs, negative revenue rows, order line count and wish-list lead count |

`QA_Summary` is separate from the 33 checks in [`scripts/qa_validation.py`](../scripts/qa_validation.py).

## Refreshing the data

The Power Query sources use an absolute file path on the author's computer. The saved data opens without it, but before refreshing on another computer or folder, point each of the four queries at your copy of `data_export/` (`Data` > `Get Data` > `Data Source Settings`).
