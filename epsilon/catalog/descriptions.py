"""Read data/descriptions.csv and format its notes."""
import csv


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


def format_notes(notes):
    """One line per (name, (meaning, synonyms)) pair, for the model prompt."""
    return "\n".join(
        f"{name}: {meaning}" + (f" (also called: {synonyms})" if synonyms else "")
        for name, (meaning, synonyms) in notes)
