"""The only module that talks to Fabric. Every query must pass the read-only rules."""
import os

import pyodbc
import sqlglot
from dotenv import load_dotenv
from sqlglot import exp
from sqlglot.tokens import TokenType

load_dotenv()

WRITES = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter,
          exp.TruncateTable, exp.Into, exp.Command, exp.Grant, exp.Revoke)
FORBIDDEN = set("INSERT UPDATE DELETE MERGE DROP ALTER CREATE TRUNCATE INTO EXEC EXECUTE GRANT REVOKE DENY "
                "BACKUP RESTORE KILL SHUTDOWN DBCC BULK OPENROWSET OPENQUERY OPENDATASOURCE".split())
QUOTED = {TokenType.STRING, TokenType.NATIONAL_STRING, TokenType.IDENTIFIER}


def assert_read_only(sql):
    """Raise ValueError unless `sql` is exactly one SELECT that changes nothing."""
    try:
        # Check the words first: the parser can mistake a second statement for a column alias.
        for token in sqlglot.tokenize(sql, read="tsql"):
            if token.token_type not in QUOTED and token.text.upper() in FORBIDDEN:
                raise ValueError(f"Blocked: {token.text.upper()} is not allowed.")
        statements = sqlglot.parse(sql, read="tsql")
    except sqlglot.errors.SqlglotError as error:
        raise ValueError("Blocked: the query could not be checked.") from error
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("Blocked: only a single SELECT is allowed.")
    for node in statements[0].walk():
        if isinstance(node, WRITES):
            raise ValueError("Blocked: the query would change something.")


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