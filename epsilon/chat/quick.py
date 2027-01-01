"""Answer common messages in code, using no tokens."""
import re

from epsilon.chat import replies

GREETINGS = {"hi", "hello", "hey", "namaste"}
ABOUT = {"what is your purpose", "who are you", "help"}
LIST_TABLES = re.compile(r"(what|which|list|show)( all| the)* tables( are)?( there| available)?")


def reply(question, catalog):
    """Return a reply, or None if the message needs more work."""
    text = " ".join(re.findall(r"[a-z]+", question.lower()))
    if text in GREETINGS:
        return f"Hello! {replies.PURPOSE}"
    if text in ABOUT:
        return replies.PURPOSE
    if LIST_TABLES.fullmatch(text):
        return replies.table_list(catalog)
    return None


def offline_reply(message):
    """Used when no OpenAI key is set."""
    if GREETINGS & set(re.findall(r"[a-z]+", message.lower())):
        return f"Hello! {replies.PURPOSE}"
    return "Running offline. Ask about an exact name, such as: What is PROJECT_CODE?"
