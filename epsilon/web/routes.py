"""The two web routes: the chat page and the chat endpoint."""
import logging
import os

from flask import Blueprint, jsonify, render_template, request

from epsilon import audit
from epsilon.catalog.loader import get_catalog
from epsilon.chat.service import respond
from epsilon.web.security import too_many

pages = Blueprint("pages", __name__)


def clean_messages(body):
    """Keep only well-formed recent messages, each cut to 1000 characters."""
    history = body.get("history") if isinstance(body, dict) else None
    if not isinstance(history, list):
        return []
    return [
        {"role": m["role"], "content": m["content"][:1000]}
        for m in history[-10:]
        if isinstance(m, dict) and m.get("role") in ("user", "assistant")
        and isinstance(m.get("content"), str) and m["content"].strip()
    ]


@pages.get("/")
def home():
    return render_template("index.html", offline=not os.getenv("AZURE_OPENAI_API_KEY"))


@pages.post("/chat")
def chat():
    if too_many(request.remote_addr):
        return jsonify(error="Too many messages. Wait a minute and try again."), 429
    messages = clean_messages(request.get_json(silent=True))
    if not messages or messages[-1]["role"] != "user":
        return jsonify(error="Send a message first."), 400
    try:
        reply, info = respond(messages, get_catalog())
    except FileNotFoundError:
        return jsonify(error="The catalog is not ready yet."), 503
    except Exception:
        logging.exception("Could not answer")
        return jsonify(error="The assistant is unavailable. Please try again."), 502
    audit.record(info)
    return jsonify(reply=reply)
