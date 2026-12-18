"""
export_or_generate_csvs.py

Generates 4 BI-ready CSV files that mirror the Online Store SQL Server
database (see schema_and_data.sql) without needing a live connection to the
UW SQL Server. The sample data below is the exact same data loaded by
schema_and_data.sql, so the numbers here match what the SQL views in
sql/analytics_views.sql would return.

Output (written next to this script, in data_export/):
    customers_crm.csv    - one row per customer, with CRM segment
    orders_fact.csv      - one row per order line item (the sales fact table)
    products_dim.csv     - one row per product, with sales/wish-list stats
    monthly_revenue.csv  - one row per year/month/category

Usage:
    pip install -r requirements.txt
    python export_or_generate_csvs.py

Open any of the CSVs directly in Excel, or point Power BI's "Get Data > Text/CSV"
at this folder.
"""

from datetime import date, datetime
from pathlib import Path

import pandas as pd

OUTPUT_DIR = Path(__file__).parent

# Fixed "as of" date for CRM recency logic (Active vs. At-Risk), so the
# exported CSVs are reproducible no matter when this script is run.
# Matches the live SQL view's GETDATE() as of when this portfolio was built.
SNAPSHOT_DATE = date(2026, 12, 18)

# A non-cancelled order's StatusID in the source schema is anything but 5.
CANCELLED_STATUS_ID = 5


# ---------------------------------------------------------------------------
# Source data - copied verbatim from schema_and_data.sql's INSERT statements
# ---------------------------------------------------------------------------

CUSTOMERS = [
    {"CustomerID": 1, "FirstName": "Emma", "LastName": "Nguyen", "Email": "emma.nguyen@email.com", "CreatedDate": "2026-01-15"},
    {"CustomerID": 2, "FirstName": "Liam", "LastName": "Patel", "Email": "liam.patel@email.com", "CreatedDate": "2026-02-03"},
    {"CustomerID": 3, "FirstName": "Olivia", "LastName": "Kim", "Email": "olivia.kim@email.com", "CreatedDate": "2026-02-20"},
    {"CustomerID": 4, "FirstName": "Noah", "LastName": "Garcia", "Email": "noah.garcia@email.com", "CreatedDate": "2026-03-11"},
    {"CustomerID": 5, "FirstName": "Ava", "LastName": "Johnson", "Email": "ava.johnson@email.com", "CreatedDate": "2026-04-02"},
    {"CustomerID": 6, "FirstName": "Ethan", "LastName": "Lee", "Email": "ethan.lee@email.com", "CreatedDate": "2026-05-18"},
    {"CustomerID": 7, "FirstName": "Mia", "LastName": "Brown", "Email": "mia.brown@email.com", "CreatedDate": "2026-06-07"},
    {"CustomerID": 8, "FirstName": "Lucas", "LastName": "Chen", "Email": "lucas.chen@email.com", "CreatedDate": "2026-07-21"},
    {"CustomerID": 9, "FirstName": "Sophia", "LastName": "Davis", "Email": "sophia.davis@email.com", "CreatedDate": "2026-08-30"},
    {"CustomerID": 10, "FirstName": "Jacob", "LastName": "Wilson", "Email": "jacob.wilson@email.com", "CreatedDate": "2026-09-14"},
]

CATEGORIES = {
    1: "Electronics",
    2: "Books",
    3: "Clothing",
    4: "Home & Kitchen",
    5: "Sports",
}

PRODUCTS = [
    {"ProductID": 1, "CategoryID": 1, "ProductName": "Wireless Earbuds", "CurrentPrice": 59.99, "UnitCost": 25.00, "StockQty": 40, "IsActive": 1},
    {"ProductID": 2, "CategoryID": 1, "ProductName": "Phone Charger", "CurrentPrice": 19.99, "UnitCost": 6.00, "StockQty": 75, "IsActive": 1},
    {"ProductID": 3, "CategoryID": 1, "ProductName": "Bluetooth Speaker", "CurrentPrice": 49.99, "UnitCost": 22.00, "StockQty": 12, "IsActive": 1},
    {"ProductID": 4, "CategoryID": 1, "ProductName": "Laptop Stand", "CurrentPrice": 34.99, "UnitCost": 12.00, "StockQty": 8, "IsActive": 1},
    {"ProductID": 5, "CategoryID": 2, "ProductName": "Intro to SQL", "CurrentPrice": 39.99, "UnitCost": 15.00, "StockQty": 20, "IsActive": 1},
    {"ProductID": 6, "CategoryID": 2, "ProductName": "Mystery Novel", "CurrentPrice": 14.99, "UnitCost": 5.00, "StockQty": 30, "IsActive": 1},
    {"ProductID": 7, "CategoryID": 2, "ProductName": "Easy Cookbook", "CurrentPrice": 24.99, "UnitCost": 9.00, "StockQty": 3, "IsActive": 1},
    {"ProductID": 8, "CategoryID": 3, "ProductName": "Husky Hoodie", "CurrentPrice": 54.99, "UnitCost": 20.00, "StockQty": 25, "IsActive": 1},
    {"ProductID": 9, "CategoryID": 3, "ProductName": "Rain Jacket", "CurrentPrice": 79.99, "UnitCost": 35.00, "StockQty": 10, "IsActive": 1},
    {"ProductID": 10, "CategoryID": 3, "ProductName": "Running Socks", "CurrentPrice": 12.99, "UnitCost": 3.00, "StockQty": 60, "IsActive": 1},
    {"ProductID": 11, "CategoryID": 4, "ProductName": "Coffee Maker", "CurrentPrice": 89.99, "UnitCost": 40.00, "StockQty": 5, "IsActive": 1},
    {"ProductID": 12, "CategoryID": 4, "ProductName": "Water Bottle", "CurrentPrice": 24.99, "UnitCost": 7.00, "StockQty": 50, "IsActive": 1},
    {"ProductID": 13, "CategoryID": 4, "ProductName": "Desk Lamp", "CurrentPrice": 29.99, "UnitCost": 11.00, "StockQty": 15, "IsActive": 1},
    {"ProductID": 14, "CategoryID": 5, "ProductName": "Yoga Mat", "CurrentPrice": 29.99, "UnitCost": 10.00, "StockQty": 18, "IsActive": 1},
    {"ProductID": 15, "CategoryID": 5, "ProductName": "Soccer Ball", "CurrentPrice": 24.99, "UnitCost": 9.00, "StockQty": 0, "IsActive": 0},
]

ORDER_STATUSES = {
    1: "Order Received",
    2: "Processing",
    3: "Shipped",
    4: "Delivered",
    5: "Cancelled",
}

# (OrderID, CustomerID, StatusID, OrderDate)
ORDERS = [
    (1, 1, 4, "2026-08-03 10:15"),
    (2, 2, 4, "2026-08-10 14:30"),
    (3, 3, 4, "2026-08-22 09:05"),
    (4, 4, 4, "2026-09-02 18:45"),
    (5, 1, 4, "2026-09-15 12:00"),
    (6, 5, 4, "2026-09-20 16:20"),
    (7, 6, 5, "2026-09-28 11:10"),   # cancelled
    (8, 7, 4, "2026-10-01 08:30"),
    (9, 2, 4, "2026-10-05 19:00"),
    (10, 8, 4, "2026-10-12 13:25"),
    (11, 9, 3, "2026-10-25 15:40"),
    (12, 3, 3, "2026-10-30 10:00"),
    (13, 1, 2, "2026-11-02 09:45"),
    (14, 7, 2, "2026-11-03 17:30"),
    (15, 5, 1, "2026-11-04 20:15"),
    (16, 4, 1, "2026-11-05 07:50"),
]

# (OrderID, ProductID, Quantity, UnitPrice, UnitCost)
ORDER_ITEMS = [
    (1, 1, 1, 49.99, 25.00),
    (1, 2, 2, 19.99, 6.00),
    (2, 1, 1, 49.99, 25.00),
    (2, 5, 1, 39.99, 15.00),
    (3, 8, 2, 54.99, 20.00),
    (3, 10, 3, 12.99, 3.00),
    (4, 11, 1, 89.99, 40.00),
    (4, 12, 2, 24.99, 7.00),
    (5, 5, 1, 39.99, 15.00),
    (5, 6, 2, 14.99, 5.00),
    (6, 14, 1, 29.99, 10.00),
    (6, 12, 1, 24.99, 7.00),
    (6, 10, 2, 12.99, 3.00),
    (7, 9, 1, 79.99, 35.00),
    (8, 1, 1, 59.99, 25.00),
    (8, 3, 1, 49.99, 22.00),
    (9, 8, 1, 54.99, 20.00),
    (9, 13, 1, 29.99, 11.00),
    (10, 1, 2, 59.99, 25.00),
    (10, 2, 1, 19.99, 6.00),
    (11, 7, 1, 24.99, 9.00),
    (11, 11, 1, 89.99, 40.00),
    (12, 4, 1, 34.99, 12.00),
    (12, 1, 1, 59.99, 25.00),
    (13, 9, 1, 79.99, 35.00),
    (13, 10, 2, 12.99, 3.00),
    (14, 12, 3, 24.99, 7.00),
    (15, 3, 1, 49.99, 22.00),
    (16, 6, 1, 14.99, 5.00),
    (16, 5, 1, 39.99, 15.00),
]

# (CustomerID, ProductID, DateAdded)
WISHLIST = [
    (1, 9, "2026-08-20"),
    (1, 11, "2026-10-02"),
    (2, 3, "2026-09-01"),
    (3, 14, "2026-09-10"),
    (3, 15, "2026-09-11"),
    (4, 1, "2026-10-15"),
    (5, 4, "2026-10-20"),
    (6, 9, "2026-10-01"),
    (10, 1, "2026-09-20"),
    (10, 8, "2026-09-20"),
    (10, 13, "2026-10-05"),
]


def build_dataframes():
    customers = pd.DataFrame(CUSTOMERS)
    customers["CreatedDate"] = pd.to_datetime(customers["CreatedDate"])

    products = pd.DataFrame(PRODUCTS)
    products["CategoryName"] = products["CategoryID"].map(CATEGORIES)

    orders = pd.DataFrame(ORDERS, columns=["OrderID", "CustomerID", "StatusID", "OrderDate"])
    orders["OrderDate"] = pd.to_datetime(orders["OrderDate"])
    orders["Status"] = orders["StatusID"].map(ORDER_STATUSES)

    order_items = pd.DataFrame(
        ORDER_ITEMS, columns=["OrderID", "ProductID", "Quantity", "UnitPrice", "UnitCost"]
    )

    wishlist = pd.DataFrame(WISHLIST, columns=["CustomerID", "ProductID", "DateAdded"])
    wishlist["DateAdded"] = pd.to_datetime(wishlist["DateAdded"])

    return customers, products, orders, order_items, wishlist


def build_orders_fact(orders, order_items, products):
    fact = order_items.merge(orders, on="OrderID").merge(
        products[["ProductID", "ProductName", "CategoryName"]], on="ProductID"
    )
    fact["Revenue"] = fact["Quantity"] * fact["UnitPrice"]
    fact["Profit"] = fact["Quantity"] * (fact["UnitPrice"] - fact["UnitCost"])

    fact = fact.rename(
        columns={
            "OrderID": "order_id",
            "CustomerID": "customer_id",
            "OrderDate": "order_date",
            "Status": "status",
            "CategoryName": "category",
            "ProductID": "product_id",
            "ProductName": "product_name",
            "Quantity": "quantity",
            "UnitPrice": "unit_price",
            "UnitCost": "unit_cost",
            "Revenue": "revenue",
            "Profit": "profit",
        }
    )
    column_order = [
        "order_id", "order_date", "customer_id", "status",
        "category", "product_id", "product_name",
        "quantity", "unit_price", "unit_cost", "revenue", "profit",
    ]
    return fact[column_order].sort_values(["order_id", "product_id"]).reset_index(drop=True)


def build_monthly_revenue(orders, order_items, products):
    valid_orders = orders[orders["StatusID"] != CANCELLED_STATUS_ID]
    merged = order_items.merge(valid_orders, on="OrderID").merge(
        products[["ProductID", "CategoryName"]], on="ProductID"
    )
    merged["Revenue"] = merged["Quantity"] * merged["UnitPrice"]
    merged["Profit"] = merged["Quantity"] * (merged["UnitPrice"] - merged["UnitCost"])
    merged["year"] = merged["OrderDate"].dt.year
    merged["month"] = merged["OrderDate"].dt.month

    grouped = (
        merged.groupby(["year", "month", "CategoryName"], as_index=False)
        .agg(units_sold=("Quantity", "sum"), revenue=("Revenue", "sum"), profit=("Profit", "sum"))
        .rename(columns={"CategoryName": "category"})
    )
    grouped["margin_pct"] = (100 * grouped["profit"] / grouped["revenue"]).round(2)
    return grouped.sort_values(["year", "month", "category"]).reset_index(drop=True)


def build_products_dim(products, orders, order_items, wishlist):
    valid_orders = orders[orders["StatusID"] != CANCELLED_STATUS_ID]
    valid_items = order_items.merge(valid_orders[["OrderID", "CustomerID"]], on="OrderID")

    units_sold = valid_items.groupby("ProductID")["Quantity"].sum()
    wish_adds = wishlist.groupby("ProductID").size()
    wish_customers = wishlist.groupby("ProductID")["CustomerID"].apply(set)

    # customers who wish-listed a product AND later bought it (non-cancelled orders)
    purchasers_by_product = valid_items.groupby("ProductID")["CustomerID"].apply(set)

    rows = []
    for _, prod in products.iterrows():
        pid = prod["ProductID"]
        wl_custs = wish_customers.get(pid, set())
        buyers = purchasers_by_product.get(pid, set())
        converted = len(wl_custs & buyers)
        conversion_rate = round(100 * converted / len(wl_custs), 2) if wl_custs else None

        rows.append(
            {
                "product_id": pid,
                "product_name": prod["ProductName"],
                "category": prod["CategoryName"],
                "current_price": prod["CurrentPrice"],
                "unit_cost": prod["UnitCost"],
                "stock_qty": prod["StockQty"],
                "is_active": prod["IsActive"],
                "units_sold": int(units_sold.get(pid, 0)),
                "wish_list_adds": int(wish_adds.get(pid, 0)),
                "wishlist_conversion_rate_pct": conversion_rate,
            }
        )
    return pd.DataFrame(rows)


def segment_customer(total_orders, total_spend, last_order_date, wish_list_count):
    if total_orders >= 3 or total_spend >= 200:
        return "VIP"
    if total_orders == 0 and wish_list_count > 0:
        return "Wish-List Lead - No Order"
    if total_orders == 0:
        return "No Activity"
    days_since = (SNAPSHOT_DATE - last_order_date.date()).days
    if days_since > 90:
        return "At-Risk"
    return "Active"


def build_customers_crm(customers, orders, order_items, wishlist):
    valid_orders = orders[orders["StatusID"] != CANCELLED_STATUS_ID]
    valid_items = order_items.merge(valid_orders, on="OrderID")
    valid_items["Revenue"] = valid_items["Quantity"] * valid_items["UnitPrice"]

    orders_per_customer = valid_items.groupby("CustomerID")["OrderID"].nunique()
    spend_per_customer = valid_items.groupby("CustomerID")["Revenue"].sum()
    last_order_per_customer = valid_items.groupby("CustomerID")["OrderDate"].max()
    wishlist_per_customer = wishlist.groupby("CustomerID").size()

    rows = []
    for _, cust in customers.iterrows():
        cid = cust["CustomerID"]
        total_orders = int(orders_per_customer.get(cid, 0))
        total_spend = round(float(spend_per_customer.get(cid, 0.0)), 2)
        last_order_date = last_order_per_customer.get(cid, pd.NaT)
        wish_list_count = int(wishlist_per_customer.get(cid, 0))

        rows.append(
            {
                "customer_id": cid,
                "first_name": cust["FirstName"],
                "last_name": cust["LastName"],
                "email": cust["Email"],
                "created_date": cust["CreatedDate"].date().isoformat(),
                "total_orders": total_orders,
                "total_spend": total_spend,
                "last_order_date": last_order_date.date().isoformat() if pd.notna(last_order_date) else "",
                "wish_list_count": wish_list_count,
                "segment": segment_customer(total_orders, total_spend, last_order_date, wish_list_count),
            }
        )
    return pd.DataFrame(rows)


def main():
    customers, products, orders, order_items, wishlist = build_dataframes()

    orders_fact = build_orders_fact(orders, order_items, products)
    monthly_revenue = build_monthly_revenue(orders, order_items, products)
    products_dim = build_products_dim(products, orders, order_items, wishlist)
    customers_crm = build_customers_crm(customers, orders, order_items, wishlist)

    orders_fact.to_csv(OUTPUT_DIR / "orders_fact.csv", index=False)
    monthly_revenue.to_csv(OUTPUT_DIR / "monthly_revenue.csv", index=False)
    products_dim.to_csv(OUTPUT_DIR / "products_dim.csv", index=False)
    customers_crm.to_csv(OUTPUT_DIR / "customers_crm.csv", index=False)

    print(f"Generated 4 CSVs in {OUTPUT_DIR} as of snapshot date {SNAPSHOT_DATE.isoformat()}:")
    print(f"  orders_fact.csv      ({len(orders_fact)} rows)")
    print(f"  monthly_revenue.csv  ({len(monthly_revenue)} rows)")
    print(f"  products_dim.csv     ({len(products_dim)} rows)")
    print(f"  customers_crm.csv    ({len(customers_crm)} rows)")


if __name__ == "__main__":
    main()
