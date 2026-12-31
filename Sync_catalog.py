"""Copy table and column names from Fabric into catalog.db. No table rows are read.

Run from the project root, by hand or once a day:  python sync_catalog.py
If anything fails, the previous catalog.db is left as it was.
"""
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from Fabric_db import run_query

CATALOG = Path(__file__).parent / "catalog.db"


def database_names():
    wanted = [n.strip() for n in os.getenv("FABRIC_DATABASES", "").split(",") if n.strip()]
    if wanted:
        return wanted
    return [r["name"] for r in run_query("SELECT name FROM sys.databases WHERE database_id > 4")]


def read_columns(db):
    safe = db.replace("]", "]]")
    rows = run_query(
        "SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME, DATA_TYPE "
        f"FROM [{safe}].INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA NOT IN ('sys','INFORMATION_SCHEMA','queryinsights')")
    return [(db, r["TABLE_SCHEMA"], r["TABLE_NAME"], r["COLUMN_NAME"], r["DATA_TYPE"]) for r in rows]


def write_catalog(rows, path=CATALOG):
    """Build a new file first, then swap it in, so the app never sees half a catalog."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.unlink(missing_ok=True)
    with closing(sqlite3.connect(tmp)) as conn:
        conn.execute("CREATE TABLE columns (db TEXT, schema_name TEXT, table_name TEXT, "
                     "column_name TEXT, data_type TEXT)")
        conn.executemany("INSERT INTO columns VALUES (?,?,?,?,?)", rows)
        conn.commit()
    os.replace(tmp, path)


def main():
    rows = []
    for db in database_names():
        found = read_columns(db)
        print(f"[{db}] {len(found)} columns")
        rows += found
    if not rows:
        sys.exit("No columns found. Keeping the old catalog. Check the VIEW DEFINITION grant.")
    write_catalog(rows)
    print(f"Saved {len(rows)} columns to {CATALOG.name}")


if __name__ == "__main__":
    main()