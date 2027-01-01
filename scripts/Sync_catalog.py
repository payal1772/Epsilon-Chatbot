"""Copy table and column names from Fabric into catalog.db. No table rows are read.

Run from the project root, by hand or once a day:  python -m scripts.sync_catalog
If anything fails, the previous catalog.db is left as it was.
"""
import os
import sys

from epsilon import config
from epsilon.catalog.store import write_rows
from epsilon.fabric.client import run_query


def database_names():
    wanted = [n.strip() for n in os.getenv("FABRIC_DATABASES", "").split(",") if n.strip()]
    if wanted:
        return wanted
    return [r["name"] for r in run_query("SELECT name FROM sys.databases WHERE database_id > 4")]


def read_columns(db):
    safe = db.replace("]", "]]")
    rows = run_query(
        "SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME "
        f"FROM [{safe}].INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA NOT IN ('sys','INFORMATION_SCHEMA','queryinsights')")
    return [(db, r["TABLE_SCHEMA"], r["TABLE_NAME"], r["COLUMN_NAME"]) for r in rows]


def main():
    rows = []
    for db in database_names():
        found = read_columns(db)
        print(f"[{db}] {len(found)} columns")
        rows += found
    if not rows:
        sys.exit("No columns found. Keeping the old catalog. Check the VIEW DEFINITION grant.")
    write_rows(rows, config.CATALOG)
    print(f"Saved {len(rows)} columns to {config.CATALOG.name}")


if __name__ == "__main__":
    main()
