"""Write and read the audit log: one JSON line per answered message, with no message text."""
import json
import logging
import time

from epsilon.config import AUDIT_LOG

_logger = logging.getLogger("audit")
_logger.setLevel(logging.INFO)
_logger.addHandler(logging.FileHandler(AUDIT_LOG, encoding="utf-8", delay=True))


def record(info):
    _logger.info(json.dumps({"time": int(time.time()), **info}))


def read():
    """Yield logged entries, skipping damaged lines."""
    for line in AUDIT_LOG.read_text(encoding="utf-8").splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue
