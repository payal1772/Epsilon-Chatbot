"""Run from the project root: python check_fabric.py"""
import os
import sys

import pyodbc
from dotenv import load_dotenv

from data.Fabric_db import run_query

load_dotenv()

missing = [k for k in ("EPSILON_SERVER", "EPSILON_DB", "DB_USERNAME",
                       "DB_PASSWORD", "OPENAI_API_KEY") if not os.getenv(k)]
if missing:
    sys.exit(f"Missing in .env: {', '.join(missing)}")
if "ODBC Driver 18 for SQL Server" not in pyodbc.drivers():
    sys.exit("Install 'ODBC Driver 18 for SQL Server' first.")

names = [r["name"] for r in run_query(
    "SELECT name FROM sys.databases WHERE database_id > 4", max_rows=100)]
print("Connected. Databases the chatbot will read:", names)

for db in names:
    cols = run_query(
        "SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME "
        f"FROM [{db}].INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA NOT IN ('sys','INFORMATION_SCHEMA','queryinsights')",
        max_rows=5000)
    tables = {}
    for c in cols:
        tables.setdefault(f"{c['TABLE_SCHEMA']}.{c['TABLE_NAME']}", []).append(c["COLUMN_NAME"])
    print(f"\n[{db}] {len(tables)} tables, {len(cols)} columns")
    for table, columns in tables.items():
        print(f"  {table}: {', '.join(columns)}")