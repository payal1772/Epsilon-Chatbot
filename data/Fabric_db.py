import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()

def run_query(sql, params=(), max_rows=50):
    pwd = os.environ["FABRIC_PASSWORD"].replace("}", "}}")
    conn = pyodbc.connect(
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server={os.environ['FABRIC_SERVER']},1433;"
        f"Database={os.environ['FABRIC_DATABASE']};"
        f"UID={os.environ['FABRIC_USER']};"
        f"PWD={{{pwd}}};"
        "Authentication=ActiveDirectoryPassword;"
        "Encrypt=yes;",
        timeout=30,
    )
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchmany(max_rows)]
    finally:
        conn.close()

if __name__ == "__main__":
    for t in run_query("SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES"):
        print(t)