"""Web routes, sign-in, rate limit and audit log. This process never connects to Fabric."""
import hmac
import json
import logging
import os
import threading
import time
from collections import defaultdict, deque

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request

import Assistant
import Catalog as catalog_module

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

LIMIT = 20  # messages per minute for each address
_hits = defaultdict(deque)
_lock = threading.Lock()

audit = logging.getLogger("audit")
audit.setLevel(logging.INFO)
audit.addHandler(logging.FileHandler(catalog_module.ROOT / "audit.log", encoding="utf-8", delay=True))

_loaded = (None, None)  # (file times, Catalog)


def get_catalog():
    """Reload when catalog.db or descriptions.csv changes, so no restart is needed."""
    global _loaded
    paths = (catalog_module.CATALOG, catalog_module.DESCRIPTIONS)
    stamp = tuple(p.stat().st_mtime_ns if p.exists() else 0 for p in paths)
    if _loaded[0] != stamp:
        _loaded = (stamp, catalog_module.Catalog(*paths))
    return _loaded[1]


@app.before_request
def require_sign_in():
    password = os.getenv("APP_PASSWORD")
    if not password:
        return Response("Set APP_PASSWORD in .env, then restart.", 503)
    auth = request.authorization
    if (auth and auth.type == "basic"
            and hmac.compare_digest((auth.username or "").encode(),
                                    os.getenv("APP_USERNAME", "epsilon").encode())
            and hmac.compare_digest((auth.password or "").encode(), password.encode())):
        return None
    return Response("Sign in to continue.", 401, {"WWW-Authenticate": 'Basic realm="Epsilon"'})


def too_many(address):
    now = time.monotonic()
    with _lock:
        hits = _hits[address]
        while hits and now - hits[0] > 60:
            hits.popleft()
        if len(hits) >= LIMIT:
            return True
        hits.append(now)
        return False


def clean_messages(body):
    history = body.get("history") if isinstance(body, dict) else None
    if not isinstance(history, list):
        return []
    return [
        {"role": m["role"], "content": m["content"][:1000]}
        for m in history[-10:]
        if isinstance(m, dict) and m.get("role") in ("user", "assistant")
        and isinstance(m.get("content"), str) and m["content"].strip()
    ]


@app.get("/")
def home():
    return render_template("index.html", offline=not os.getenv("AZURE_OPENAI_API_KEY"))


@app.post("/chat")
def chat():
    if too_many(request.remote_addr):
        return jsonify(error="Too many messages. Wait a minute and try again."), 429
    messages = clean_messages(request.get_json(silent=True))
    if not messages or messages[-1]["role"] != "user":
        return jsonify(error="Send a message first."), 400
    try:
        reply, info = Assistant.respond(messages, get_catalog())
    except FileNotFoundError:
        return jsonify(error="The catalog is not ready yet."), 503
    except Exception:
        logging.exception("Could not answer")
        return jsonify(error="The assistant is unavailable. Please try again."), 502
    audit.info(json.dumps({"time": int(time.time()), **info}))
    return jsonify(reply=reply)


if __name__ == "__main__":
    app.run(port=5000)