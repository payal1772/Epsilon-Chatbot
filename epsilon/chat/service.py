"""Choose how to answer a message, cheapest way first."""
from epsilon.catalog import search
from epsilon.chat import llm, quick, replies
from epsilon.chat.metadata_questions import column_description, column_tables, table_purpose


def respond(messages, catalog):
    """Return (reply, info). `info` goes to the audit log and holds no message text."""
    question = messages[-1]["content"]

    # 1. Greetings and fixed questions, answered in code.
    reply = quick.reply(question, catalog)
    if reply:
        return reply, _info("quick")

    # 2. Table and column questions, answered from the metadata tables.
    earlier = [m["content"] for m in messages[:-1] if m["role"] == "user"]
    result = (column_tables(question, catalog)
              or table_purpose(question, earlier)
              or column_description(question))
    if result:
        reply, name = result
        return reply, _info("description", [name])

    # 3. A name that is in the catalog.
    names = catalog.exact(question)
    if names:
        return replies.locations(names, catalog), _info("exact", names[:10])

    # 4. Everything else needs the model.
    if llm.get_client() is None:
        return quick.offline_reply(question), _info("offline")
    return _ask_model(messages, catalog)


def _ask_model(messages, catalog):
    recent = " ".join([m["content"] for m in messages if m["role"] == "user"][-2:])
    subset = search.select(catalog, recent)
    everything = (catalog.schema_text, catalog.notes_text)
    answer, tokens = llm.ask(messages, *(subset or everything))

    # The search may have missed the right table, so try once with everything.
    if subset and (not answer or answer.kind == "not_found"):
        answer, more = llm.ask(messages, *everything)
        tokens = {k: tokens.get(k, 0) + more.get(k, 0) for k in set(tokens) | set(more)}

    if not answer:
        return replies.NOT_FOUND, {**_info("no_output"), **tokens}
    reply, matched, rejected = replies.from_answer(answer, catalog)
    return reply, {**_info(answer.kind, matched, rejected), **tokens}


def _info(kind, matched=(), rejected=()):
    return {"kind": kind, "matched": list(matched), "rejected": list(rejected)}
