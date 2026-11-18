# Online Store Database

A SQL Server database for a small online store, built for INFO 330 at the University of Washington.

**Team:** Itgel Enkhbayar and Eshaan Garg (Group 2 CB)

## What it does

- Customers save addresses, browse products, keep a wish list, place orders, pay, and track shipments
- Old orders keep the price the customer paid, even after a product price changes
- The owner can see best sellers, monthly profit, and low stock

## Design

- 11 tables in third normal form: Customer, Address, Category, Product, OrderStatus, Orders, OrderItem, Payment, Shipment, WishListItem, Review
- 2 associative tables: OrderItem and WishListItem
- Price and cost are copied into OrderItem when an order is placed, so past orders and profit stay correct
- CHECK constraints, a UNIQUE email, and 6 indexes for the most common searches
- Test data with a cancelled order, a price change, and a product that never sold

![ER diagram](docs/er-diagram.png)

## Files

| File | What it is |
|---|---|
| `schema_and_data.sql` | Creates the tables and indexes, loads test data, and has the 11 use case queries |
| `extra_reports.sql` | 5 more report queries: payment methods, category sales, top customers, unsold products, carrier speed |
| `docs/INFO_330_Project_1_report.pdf` | The full written report |
| `docs/er-diagram.png` | The ER diagram |

## How to run it

1. Open `schema_and_data.sql` in a SQL Server client such as VS Code with the SQL Server (mssql) extension
2. Connect to a SQL Server or Azure SQL database that you own
3. Run the file. It drops and recreates the tables, so do not run it on a database that has other data
4. Run any query from `extra_reports.sql`

## Tech

SQL Server, T-SQL, VS Code
