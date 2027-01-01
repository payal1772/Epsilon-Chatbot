"""Sign-in and rate limit."""
import hmac
import os
import threading
import time
from collections import defaultdict, deque

from flask import Response, request

LIMIT = 20  # messages per minute for each address
_hits = defaultdict(deque)
_lock = threading.Lock()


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
