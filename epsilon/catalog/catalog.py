"""Look names up in the catalog."""
import re

from epsilon import config
from epsilon.catalog.descriptions import format_notes, read_descriptions
from epsilon.catalog.store import read_rows

# Only short "what is X" / "where is X" questions skip the model.
EXACT = re.compile(
    r"^\s*(?:(?:what\s+is|what's|where\s+is|where's|find)\s+)?(?:the\s+)?"
    r"([A-Za-z0-9_]+)(?:\s+(column|table))?\s*\??\s*$", re.IGNORECASE)


class Catalog:
    def __init__(self, path=config.CATALOG, descriptions=config.DESCRIPTIONS):
        rows = read_rows(path)
        docs = read_descriptions(descriptions)

        self.tables = []
        self.columns = {}        # full table name -> its column names
        self.known = {}          # lower-case full name -> full name
        self.notes = {}          # full name -> (meaning, synonyms)
        self.by_column = {}      # lower-case column -> full names
        self.by_table = {}       # lower-case table -> full names
        names = []
        for db, schema, table, column in rows:
            table_name = f"[{db}].[{schema}].[{table}]"
            name = f"{table_name}.[{column}]"
            d, s, t, c = db.lower(), schema.lower(), table.lower(), column.lower()
            names.append(name)
            self.columns.setdefault(table_name, []).append(column)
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

        self.schema_text = "\n".join(names)
        self.notes_text = format_notes(self.notes.items())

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
