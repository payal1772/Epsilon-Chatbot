import logging
import os
import re
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from openai import OpenAI
from pydantic import BaseModel

from data.Fabric_db import run_query

load_dotenv()
app = Flask(__name__)
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
client = OpenAI(timeout=30, max_retries=1) if os.getenv("OPENAI_API_KEY") else None

DATA_DIR = Path(__file__).parent / "data"
DOCS = "\n\n".join(
    f"[Source: {f.name}]\n{f.read_text(encoding='utf-8')}"
    for f in sorted(DATA_DIR.iterdir()) if f.suffix in {".txt", ".md", ".csv"}
)
# "COLUMN_NAME: meaning" lines from the dictionary files
MEANINGS = {
    key.strip().lower(): value.strip()
    for key, sep, value in (line.partition(":") for line in DOCS.splitlines())
    if sep
}
PURPOSE = "I'm the Epsilon data assistant. I tell you which table and column holds your data."
NOT_FOUND = "I couldn't find that in the tables I can see. Try describing the data differently."
NO_VALUES = "I only show where data is stored, not the data itself."


def load_schema():
    """Read table and column names only. No table rows are queried."""
    names = [r["name"] for r in run_query(
        "SELECT name FROM sys.databases WHERE database_id > 4", max_rows=100)]
    return [
        f"[{db}].[{c['TABLE_SCHEMA']}].[{c['TABLE_NAME']}].[{c['COLUMN_NAME']}]"
        for db in names
        for c in run_query(
            "SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME "
            f"FROM [{db}].INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA NOT IN ('sys','INFORMATION_SCHEMA','queryinsights')",
            max_rows=5000)
    ]


COLUMNS = load_schema() if client else []
TABLES = sorted({c.rsplit(".[", 1)[0] for c in COLUMNS})
KNOWN = {name.lower(): name for name in COLUMNS + TABLES}

INSTRUCTIONS = f"""You find where data is stored. You have no access to table rows.
Choose one kind:
- locations: the user asks where data is, or what a table or column is. Put the matching
  names in `names`, copied exactly from SCHEMA. Best match first, at most 10.
- list_tables: the user asks which tables exist.
- values: the user asks for actual data, such as rows, totals or a value.
  Put the columns that would hold it in `names`.
- unclear: the question is too vague. Put one short question in `question`.
- purpose: greetings, or questions about what you do.
- not_found: nothing in SCHEMA matches. Never guess a name.

SCHEMA:
{chr(10).join(COLUMNS)}

DESCRIPTIONS:
{DOCS}"""


class Answer(BaseModel):
    kind: Literal["locations", "list_tables", "values", "unclear", "purpose", "not_found"]
    names: list[str]
    question: str


def describe(name):
    meaning = MEANINGS.get(name.rsplit(".[", 1)[-1].rstrip("]").lower())
    return f"{name}: {meaning}" if meaning else name


def build_reply(answer):
    """Write the reply in code so that only real names can appear."""
    if answer.kind == "purpose":
        return PURPOSE
    if answer.kind == "unclear":
        return answer.question or "Which data are you looking for?"
    if answer.kind == "list_tables":
        more = f"\n...and {len(TABLES) - 40} more." if len(TABLES) > 40 else ""
        return "Tables:\n" + "\n".join(TABLES[:40]) + more if TABLES else NOT_FOUND

    found = list(dict.fromkeys(
        KNOWN[n.lower()] for n in answer.names if n.lower() in KNOWN))[:10]
    if not found:
        return NO_VALUES if answer.kind == "values" else NOT_FOUND
    intro = NO_VALUES + " You'll find it here:" if answer.kind == "values" else "You'll find it here:"
    return intro + "\n" + "\n".join(describe(n) for n in found)


def ask_model(messages):
    response = client.responses.parse(
        model=MODEL, instructions=INSTRUCTIONS, input=messages, text_format=Answer)
    return build_reply(response.output_parsed) if response.output_parsed else NOT_FOUND


def offline_reply(message):
    words = set(re.findall(r"[a-z0-9_]+", message.lower()))
    if words & {"hi", "hello", "hey", "namaste"}:
        return f"Hello! {PURPOSE}"
    if words & {"purpose", "help", "who"}:
        return PURPOSE
    hits = [line for line in DOCS.splitlines()
            if ":" in line and line.split(":")[0].strip().lower() in words]
    return "\n".join(hits) or "I don't know. Try a column name, such as PROJECT_CODE."


@app.get("/")
def home():
    return render_template("index.html", offline=client is None)


@app.post("/chat")
def chat():
    body = request.get_json(silent=True)
    history = body.get("history") if isinstance(body, dict) else None
    if not isinstance(history, list):
        return jsonify(error="Send a message first."), 400
    messages = [
        {"role": m["role"], "content": m["content"][:1000]}
        for m in history[-10:]
        if isinstance(m, dict) and m.get("role") in ("user", "assistant")
        and isinstance(m.get("content"), str) and m["content"].strip()
    ]
    if not messages or messages[-1]["role"] != "user":
        return jsonify(error="Send a message first."), 400
    if client is None:
        return jsonify(reply=offline_reply(messages[-1]["content"]))
    try:
        return jsonify(reply=ask_model(messages))
    except Exception:
        logging.exception("OpenAI request failed")
        return jsonify(error="The assistant is unavailable. Please try again."), 502


if __name__ == "__main__":
    app.run(port=5000)