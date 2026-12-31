"""Read catalog.db and data/descriptions.csv, and look names up."""
import csv
import re
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).parent
CATALOG = ROOT / "catalog.db"
DESCRIPTIONS = ROOT / "data" / "descriptions.csv"

# Only short "what is X" / "where is X" questions skip the model.
EXACT = re.compile(
    r"^\s*(?:(?:what\s+is|what's|where\s+is|where's|find)\s+)?(?:the\s+)?"
    r"([A-Za-z0-9_]+)(?:\s+(column|table))?\s*\??\s*$", re.IGNORECASE)


def read_descriptions(path):
    """{(db, schema, table, column): (meaning, synonyms)}. Blank cells mean 'any'."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {
            tuple((row.get(k) or "").strip().lower() for k in ("database", "schema", "table", "column")):
                ((row.get("meaning") or "").strip(), (row.get("synonyms") or "").strip())
            for row in csv.DictReader(f)
        }


class Catalog:
    def __init__(self, path=CATALOG, descriptions=DESCRIPTIONS):
        if not path.exists():
            raise FileNotFoundError("catalog.db is missing. Run: python sync_catalog.py")
        with closing(sqlite3.connect(path)) as conn:
            rows = conn.execute(
                "SELECT db, schema_name, table_name, column_name FROM columns "
                "ORDER BY 1, 2, 3, 4").fetchall()
        docs = read_descriptions(descriptions)

        self.tables = []
        self.known = {}          # lower-case full name -> full name
        self.notes = {}          # full name -> (meaning, synonyms)
        self.by_column = {}      # lower-case column -> full names
        self.by_table = {}       # lower-case table -> full names
        columns = []
        for db, schema, table, column in rows:
            table_name = f"[{db}].[{schema}].[{table}]"
            name = f"{table_name}.[{column}]"
            d, s, t, c = db.lower(), schema.lower(), table.lower(), column.lower()
            columns.append(name)
            self.known[name.lower()] = name
            self.by_column.setdefault(c, []).append(name)
            note = docs.get((d, s, t, c)) or docs.get(("", "", t, c)) or docs.get(("", "", "", c))
            if note:
                self.notes[name] = note
            if table_name.lower() not in self.known:
                self.tables.append(table_name)
                self.known[table_name.lower()] = table_name
                self.by_table.setdefault(t, []).append(table_name)
                table_note = docs.get((d, s, t, "")) or docs.get(("", "", t, ""))
                if table_note:
                    self.notes[table_name] = table_note

        self.schema_text = "\n".join(columns)
        self.notes_text = "\n".join(
            f"{name}: {meaning}" + (f" (also called: {synonyms})" if synonyms else "")
            for name, (meaning, synonyms) in self.notes.items())

    def describe(self, name):
        meaning = self.notes.get(name, ("", ""))[0]
        return f"{name}: {meaning}" if meaning else name

    def exact(self, message):
        """Full names matching a direct name question, or [] to let the model handle it."""
        match = EXACT.match(message)
        if not match:
            return []
        word, kind = match.group(1).lower(), (match.group(2) or "").lower()
        if kind == "table":
            return self.by_table.get(word, [])
        if kind == "column":
            return self.by_column.get(word, [])
        return self.by_column.get(word, []) + self.by_table.get(word, [])