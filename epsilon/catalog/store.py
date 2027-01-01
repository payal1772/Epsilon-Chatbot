"""Read and write catalog.db, the SQLite copy of table and column names."""
import os
import sqlite3
from contextlib import closing


def read_rows(path):
    """(db, schema, table, column) for every column, sorted."""
    if not path.exists():
        raise FileNotFoundError("catalog.db is missing. Run: python -m scripts.sync_catalog")
    with closing(sqlite3.connect(path)) as conn:
        return conn.execute(
            "SELECT db, schema_name, table_name, column_name FROM columns "
            "ORDER BY 1, 2, 3, 4").fetchall()


def write_rows(rows, path):
    """Build a new file first, then swap it in, so the app never sees half a catalog."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.unlink(missing_ok=True)
    with closing(sqlite3.connect(tmp)) as conn:
        conn.execute("CREATE TABLE columns (db TEXT, schema_name TEXT, table_name TEXT, "
                     "column_name TEXT)")
        conn.executemany("INSERT INTO columns VALUES (?,?,?,?)", rows)
        conn.commit()
    os.replace(tmp, path)
