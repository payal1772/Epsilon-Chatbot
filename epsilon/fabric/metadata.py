"""Queries on the two description tables."""
from epsilon.fabric.client import run_query

# Change these to match your description tables.
TABLE_NOTES = "[dbo].[dd_descriptions]"
COLUMN_NOTES = "[dbo].[dd_column_description]"
TABLE_NAME = "[table_name]"
COLUMN_NAME = "[column_name]"
TEXT = "[description]"


def table_notes(table):
    """Up to three distinct descriptions of a table."""
    rows = run_query(
        f"SELECT TOP 3 {TEXT} AS text FROM {TABLE_NOTES} "
        f"WHERE LOWER({TABLE_NAME}) = LOWER(?) AND {TEXT} IS NOT NULL",
        (table,))
    return list(dict.fromkeys(str(r["text"]).strip() for r in rows if str(r["text"]).strip()))


def table_columns(table):
    rows = run_query(
        f"SELECT DISTINCT {COLUMN_NAME} AS col FROM {COLUMN_NOTES} "
        f"WHERE LOWER({TABLE_NAME}) = LOWER(?) ORDER BY 1",
        (table,))
    return [r["col"] for r in rows]


def tables_with_column(column):
    """(table name, description) for every table recorded as having this column."""
    rows = run_query(
        f"SELECT {TABLE_NAME} AS tbl, MAX(CAST({TEXT} AS NVARCHAR(1000))) AS text "
        f"FROM {COLUMN_NOTES} WHERE LOWER({COLUMN_NAME}) = LOWER(?) "
        f"GROUP BY {TABLE_NAME} ORDER BY 1",
        (column,))
    return [(r["tbl"], str(r["text"] or "").strip()) for r in rows]


def column_notes(column):
    """Up to ten (table name, description) pairs for a column name."""
    rows = run_query(
        f"SELECT DISTINCT TOP 10 {TABLE_NAME} AS tbl, CAST({TEXT} AS NVARCHAR(1000)) AS text "
        f"FROM {COLUMN_NOTES} WHERE LOWER({COLUMN_NAME}) = LOWER(?) ORDER BY 1",
        (column,))
    return [(r["tbl"], str(r["text"] or "").strip()) for r in rows]
