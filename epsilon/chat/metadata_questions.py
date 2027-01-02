"""Recognise table and column questions and reply from metadata. No model call."""
import logging
import re

from epsilon.fabric import metadata

DATA_REQUEST = re.compile(r"\b(how many|rows?|records?|total|count)\b", re.IGNORECASE)
REFERS_BACK = re.compile(r"\b(this|that|the same) (table|view)\b|\bit\b", re.IGNORECASE)
ASKS = re.compile(r"\b(purpose|describe|description|used for|what does)\b", re.IGNORECASE)
TABLE_NAME = re.compile(r"\b[A-Za-z0-9]+_\w+")   # a word with an underscore
SKIP = set("a about all an any called can column contain contains description describe find for "
           "from get give has have i in is me name named of please purpose show table tables tell "
           "the this what where which with".split())
ASKS_WHICH_TABLE = re.compile(
    r"\b(which|what)\s+tables?\b|\btable\s+names?\b|\bwhere\b.*\bcolumn\b", re.IGNORECASE)
NAMED = (   # the ways a question can point at a column, most certain first
    re.compile(r"""["'`\[](\w+)["'`\]]"""),
    re.compile(r"\b(?:named|called)\s+(\w+)", re.IGNORECASE),
    re.compile(r"\b(?:contains?|has|have|includes?)\s+(?:the\s+|a\s+)?(\w+)(?:\s+column)?\s*\??\s*$",
               re.IGNORECASE),
)
MAX_LISTED = 40


def table_purpose(question, earlier=()):
    """Return (reply, table name) for a table named in the question, or None.

    `earlier` holds the user's previous messages, used for "this table".
    """
    if DATA_REQUEST.search(question):
        return None
    texts = [question]
    if REFERS_BACK.search(question):
        texts += list(reversed(earlier))
    for text in texts:
        for name in TABLE_NAME.findall(text):
            reply = _describe_table(name)
            if reply:
                return reply, name
    return None


def column_tables(question, catalog):
    """Return (reply, column name) listing the tables that have a column, or None."""
    if not ASKS_WHICH_TABLE.search(question):
        return None
    name = _column_name(question)
    if not name:
        return None
    try:
        rows = metadata.tables_with_column(name)
    except Exception:   # Fabric unreachable: the local catalog can still answer
        logging.exception("Column description lookup failed")
        rows = []
    if not rows:
        rows = [(full.rsplit(".[", 1)[0], catalog.notes.get(full, ("", ""))[0])
                for full in catalog.by_column.get(name.lower(), [])]
    if not rows:
        return None     # not a column we know, so let the normal steps handle it
    lines = [f"{table}: {note}" if note else str(table) for table, note in rows[:MAX_LISTED]]
    if len(rows) > MAX_LISTED:
        lines.append(f"...and {len(rows) - MAX_LISTED} more.")
    return f"Column {name} is in:\n" + "\n".join(lines), name


def column_description(question):
    """Return (reply, column name), or None if this is not a column description question."""
    if "column" not in question.lower() or not ASKS.search(question):
        return None
    name = _column_name(question)
    if not name:
        return None
    rows = metadata.column_notes(name)
    if not rows:
        return f"I couldn't find a description for column {name}.", name
    lines = [f"{table}: {note or 'no description yet'}" for table, note in rows]
    return f"{name} is in:\n" + "\n".join(lines), name


def _describe_table(name):
    """Description and columns on record for `name`, or None if there are neither."""
    notes = metadata.table_notes(name)
    columns = metadata.table_columns(name)
    if not notes and not columns:
        return None
    reply = f"{name}: " + ("\n".join(notes) or "no description yet")
    if columns:
        reply += f"\n\nColumns ({len(columns)}): " + ", ".join(columns)
    return reply


def _column_name(question):
    """Pick the column name out of a question, or None."""
    for pattern in NAMED:
        match = pattern.search(question)
        if match and match.group(1).lower() not in SKIP:
            return match.group(1)
    words = re.findall(r"\w+", question)
    for word in words:   # names like ClosedDate or Drawing_Ref_No
        if "_" in word or re.search(r"[a-z][A-Z]", word):
            return word
    for i, word in enumerate(words):   # otherwise the word beside "column"
        if word.lower() == "column":
            for near in words[max(i - 1, 0):i] + words[i + 1:i + 2]:
                if near.lower() not in SKIP:
                    return near
    return None