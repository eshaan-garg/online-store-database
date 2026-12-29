# Bronze: raw source data

Data as first captured, before any modeling or calculation. This folder holds only this note. The files stay where they are so that existing paths keep working.

| Source | What it holds |
|---|---|
| [`../schema_and_data.sql`](../schema_and_data.sql), Part 2 (`INSERT` statements) | The original sample rows for all 11 tables |
| [`../data_export/export_or_generate_csvs.py`](../data_export/export_or_generate_csvs.py), "Source data" lists | A hand-kept Python copy of the subset of those rows needed for the exports |

There are no raw CSV or load files in this project. All sample data is written directly in the two files above.

**Keep in sync:** the Python lists do not read from SQL. A change to the `INSERT` statements must be repeated in the Python script, and nothing checks that the two agree.

Next layer: [`../silver/`](../silver/README.md)
