"""Decide what the user wants and write the reply. Only real names can appear."""
import os
import re
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel
import search
from urllib.parse import urlsplit
from Fabric_db import run_query

PURPOSE = "I'm the Epsilon data assistant. I tell you which table and column holds your data."
NOT_FOUND = "I couldn't find that in the tables I can see. Try describing the data differently."
NO_VALUES = "I only show where data is stored, not the data itself."

INSTRUCTIONS = """You find where data is stored. You have no access to table rows.
Choose one kind:
- locations: the user asks where data is, or what a table or column is. Put the matching
  names in `names`, copied exactly from SCHEMA. Best match first, at most 10.
- list_tables: the user asks which tables exist.
- values: the user asks for actual data, such as rows, totals or a value.
  Put the columns that would hold it in `names`.
- row_count: the user asks for the total number of rows in a table. Put the table name,
  not a column, in `names`. For a filtered count, choose values instead.
- unclear: the question is too vague. Put one short question in `question`.
- purpose: greetings, or questions about what you do.
- not_found: nothing in SCHEMA matches. Never guess a name.

SCHEMA:
{schema}

DESCRIPTIONS:
{notes}"""


class Answer(BaseModel):
    kind: Literal["locations", "list_tables", "values", "unclear", "purpose", "not_found","row_count"]
    names: list[str]
    question: str

client = None


def get_client():
    global client
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    key = os.getenv("AZURE_OPENAI_API_KEY")
    if client is None and endpoint and key:
        host = urlsplit(endpoint.strip()).netloc
        client = OpenAI(base_url=f"https://{host}/openai/v1/", api_key=key,
                        timeout=30, max_retries=1)
    return client


def token_usage(response):
    usage = response.usage
    if usage is None:
        return {}
    details = usage.input_tokens_details
    return {"input_tokens": usage.input_tokens,
            "cached_tokens": details.cached_tokens if details else 0,
            "output_tokens": usage.output_tokens}

def listing(intro, names, catalog):
    more = f"\n...and {len(names) - 10} more." if len(names) > 10 else ""
    return intro + "\n" + "\n".join(catalog.describe(n) for n in names[:10]) + more

def build_reply(answer, catalog):
    """Return (reply, matched names, rejected names)."""
    if answer.kind == "purpose":
        return PURPOSE, [], []
    if answer.kind == "unclear":
        return answer.question or "Which data are you looking for?", [], []
    if answer.kind == "not_found":
        return NOT_FOUND, [], []
    if answer.kind == "list_tables":
        tables = catalog.tables
        if not tables:
            return NOT_FOUND, [], []
        more = f"\n...and {len(tables) - 40} more." if len(tables) > 40 else ""
        return "Tables:\n" + "\n".join(tables[:40]) + more, [], []
    if answer.kind == "row_count":
        tables = [catalog.known[n.lower()] for n in answer.names if n.lower() in catalog.known]
        tables = [t for t in tables if t in catalog.tables][:3]
        if not tables:
            return NOT_FOUND, [], answer.names
        lines = []
        for table in tables:
            target = ".".join(f"[{p.replace(']', ']]')}]" for p in table[1:-1].split("].["))
            total = run_query(f"SELECT COUNT_BIG(*) AS total FROM {target}")[0]["total"]
            lines.append(f"{table}: {total:,} rows")
        return "\n".join(lines), tables, []
    
    found = list(dict.fromkeys(
        catalog.known[n.lower()] for n in answer.names if n.lower() in catalog.known))[:10]
    rejected = [n for n in answer.names if n.lower() not in catalog.known]
    if not found:
        return (NO_VALUES if answer.kind == "values" else NOT_FOUND), [], rejected
    intro = "You'll find it here:"
    if answer.kind == "values":
        intro = f"{NO_VALUES} {intro}"
    return listing(intro, found, catalog), found, rejected


def offline_reply(message, catalog):
    if set(re.findall(r"[a-z]+", message.lower())) & {"hi", "hello", "hey", "namaste"}:
        return f"Hello! {PURPOSE}"
    return "Running offline. Ask about an exact name, such as: What is PROJECT_CODE?"


def quick_reply(question, catalog):
    """Answer common messages in code, using no tokens."""
    text = " ".join(re.findall(r"[a-z]+", question.lower()))
    if text in ("hi", "hello", "hey", "namaste"):
        return f"Hello! {PURPOSE}"
    if text in ("what is your purpose", "who are you", "help"):
        return PURPOSE
    if re.fullmatch(r"(what|which|list|show)( all| the)* tables( are)?( there| available)?", text):
        return build_reply(Answer(kind="list_tables", names=[], question=""), catalog)[0]
    return None


def ask_model(messages, schema, notes):
    """One model call. Return (answer, token counts)."""
    response = get_client().responses.parse(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        instructions=INSTRUCTIONS.format(schema=schema, notes=notes),
        input=messages[-4:],
        text_format=Answer,
    )
    return response.output_parsed, token_usage(response)


def respond(messages, catalog):
    """Return (reply, info). `info` goes to the audit log and holds no message text."""
    question = messages[-1]["content"]
    reply = quick_reply(question, catalog)
    if reply:
        return reply, {"kind": "quick", "matched": [], "rejected": []}
    names = catalog.exact(question)
    if names:
        reply = listing("You'll find it here:", names, catalog)
        return reply, {"kind": "exact", "matched": names[:10], "rejected": []}
    if get_client() is None:
        return offline_reply(question, catalog), {"kind": "offline", "matched": [], "rejected": []}

    recent = " ".join([m["content"] for m in messages if m["role"] == "user"][-2:])
    subset = search.select(catalog, recent)
    answer, tokens = ask_model(messages, *(subset or (catalog.schema_text, catalog.notes_text)))

    # The search may have missed the right table, so try once with everything.
    if subset and (not answer or answer.kind == "not_found"):
        answer, more = ask_model(messages, catalog.schema_text, catalog.notes_text)
        tokens = {k: tokens.get(k, 0) + more.get(k, 0) for k in set(tokens) | set(more)}

    if not answer:
        return NOT_FOUND, {"kind": "no_output", "matched": [], "rejected": [], **tokens}
    reply, matched, rejected = build_reply(answer, catalog)
    return reply, {"kind": answer.kind, "matched": matched, "rejected": rejected, **tokens}