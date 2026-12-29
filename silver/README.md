# Silver: cleaned, normalized (3NF) tables

The 11 SQL Server tables created by [`../schema_and_data.sql`](../schema_and_data.sql), Part 1. They live in the database, so this folder holds only this note.

`Customer`, `Address`, `Category`, `Product`, `OrderStatus`, `Orders`, `OrderItem`, `Payment`, `Shipment`, `WishListItem`, `Review`

## How quality is enforced

The database rejects bad rows as they are loaded:

- Primary and foreign keys
- `NOT NULL` and `UNIQUE` constraints (for example, one account per email)
- `CHECK` constraints (non-negative prices and stock, quantity above 0, ratings 1 to 5, delivery on or after shipping)

Third normal form comes from the table design (see the [ER diagram](../docs/er-diagram.png)). `OrderItem` intentionally stores the price and cost at the time of sale.

## What the Python QA script does and does not cover

[`../scripts/qa_validation.py`](../scripts/qa_validation.py) does **not** query these tables or test for 3NF. It checks the four CSV exports in the [Gold layer](../gold/README.md).

Previous layer: [`../bronze/`](../bronze/README.md) · Next layer: [`../gold/`](../gold/README.md)
