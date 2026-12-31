"""Pick the tables that look relevant, so only those are sent to the model."""
import math
import re

MAX_TABLES = 6
STOPWORDS = set("a an and are be by can column data do does for find from give how i in is it me my "
                "of on or our show stored table tell that the there this to we what where which who with".split())


def words(text):
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)   # ProjectCode -> Project Code
    found = re.findall(r"[a-z0-9]+", text.lower())
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in found if w not in STOPWORDS}


def select(catalog, question):
    """Return (schema_text, notes_text) for the best tables, or None if nothing matches."""
    columns = {}
    for names in catalog.by_column.values():
        for name in names:
            table, column = name.rsplit(".[", 1)
            columns.setdefault(table, []).append(column.rstrip("]"))

    own, all_words = {}, {}
    for table, cols in columns.items():
        own[table] = words(table.rsplit(".[", 1)[-1])
        notes = [catalog.notes.get(n, ("", "")) for n in [table] + [f"{table}.[{c}]" for c in cols]]
        all_words[table] = own[table] | words(" ".join(cols + [" ".join(n) for n in notes]))

    asked = words(question)
    count = {w: sum(w in found for found in all_words.values()) for w in asked}
    scores = {}
    for table, found in all_words.items():
        score = sum(math.log(1 + len(columns) / count[w]) * (2 if w in own[table] else 1)
                    for w in asked & found)
        if score:
            scores[table] = score
    if not scores:
        return None

    best = sorted(scores, key=lambda t: (-scores[t], t))[:MAX_TABLES]
    schema = "Each line is a table, then its columns. Write a column as table.[column].\n" + "\n".join(
        f"{t}: " + ", ".join(f"[{c}]" for c in sorted(columns[t])) for t in best)
    notes = "\n".join(
        f"{name}: {meaning}" + (f" (also called: {synonyms})" if synonyms else "")
        for name, (meaning, synonyms) in catalog.notes.items()
        if name in best or name.rsplit(".[", 1)[0] in best)
    return schema, notes