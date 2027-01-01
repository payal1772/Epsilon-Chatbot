"""Fixed texts and reply formatting. Only names that exist in the catalog can appear."""

PURPOSE = "I'm the Epsilon data assistant. I tell you which table and column holds your data."
NOT_FOUND = "I couldn't find that in the tables I can see. Try describing the data differently."
NO_VALUES = "I only show where data is stored, not the data itself."
FOUND = "You'll find it here:"


def locations(names, catalog, intro=FOUND):
    more = f"\n...and {len(names) - 10} more." if len(names) > 10 else ""
    return intro + "\n" + "\n".join(catalog.describe(n) for n in names[:10]) + more


def table_list(catalog):
    tables = catalog.tables
    if not tables:
        return NOT_FOUND
    more = f"\n...and {len(tables) - 40} more." if len(tables) > 40 else ""
    return "Tables:\n" + "\n".join(tables[:40]) + more


def from_answer(answer, catalog):
    """Turn the model's answer into (reply, matched names, rejected names)."""
    if answer.kind == "purpose":
        return PURPOSE, [], []
    if answer.kind == "unclear":
        return answer.question or "Which data are you looking for?", [], []
    if answer.kind == "not_found":
        return NOT_FOUND, [], []
    if answer.kind == "list_tables":
        return table_list(catalog), [], []

    found = list(dict.fromkeys(
        catalog.known[n.lower()] for n in answer.names if n.lower() in catalog.known))[:10]
    rejected = [n for n in answer.names if n.lower() not in catalog.known]
    if not found:
        return (NO_VALUES if answer.kind == "values" else NOT_FOUND), [], rejected
    intro = f"{NO_VALUES} {FOUND}" if answer.kind == "values" else FOUND
    return locations(found, catalog, intro), found, rejected
