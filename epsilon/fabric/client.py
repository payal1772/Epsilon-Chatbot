"""The only module that connects to Fabric."""
import os

import pyodbc

from epsilon import config  # noqa: F401  (loads .env)
from epsilon.fabric.guard import assert_read_only


def _braced(value):
    """Quote a value for an ODBC connection string."""
    return "{" + value.replace("}", "}}") + "}"


def run_query(sql, params=(), max_rows=None):
    """Run one read-only query and return the rows as dicts."""
    assert_read_only(sql)
    conn = pyodbc.connect(
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server={os.environ['EPSILON_SERVER']},1433;"
        f"Database={_braced(os.environ['EPSILON_DB'])};"
        f"UID={os.environ['DB_USERNAME']};"
        f"PWD={_braced(os.environ['DB_PASSWORD'])};"
        "Authentication=ActiveDirectoryPassword;"
        "Encrypt=yes;",
        timeout=30,
        autocommit=False,
    )
    try:
        conn.timeout = 60
        cur = conn.cursor()
        cur.execute(sql, params)
        names = [c[0] for c in cur.description]
        rows = cur.fetchmany(max_rows) if max_rows else cur.fetchall()
        return [dict(zip(names, row)) for row in rows]
    finally:
        try:
            conn.rollback()
        finally:
            conn.close()