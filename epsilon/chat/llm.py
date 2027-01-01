"""The only module that talks to Azure OpenAI."""
import os
from typing import Literal
from urllib.parse import urlsplit

from openai import OpenAI
from pydantic import BaseModel

INSTRUCTIONS = """You find where data is stored. You have no access to table rows.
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
{schema}

DESCRIPTIONS:
{notes}"""


class Answer(BaseModel):
    kind: Literal["locations", "list_tables", "values", "unclear", "purpose", "not_found"]
    names: list[str]
    question: str


_client = None


def get_client():
    """Return the shared client, or None when no endpoint or key is set."""
    global _client
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    key = os.getenv("AZURE_OPENAI_API_KEY")
    if _client is None and endpoint and key:
        host = urlsplit(endpoint.strip()).netloc
        _client = OpenAI(base_url=f"https://{host}/openai/v1/", api_key=key,
                         timeout=30, max_retries=1)
    return _client


def ask(messages, schema, notes):
    """One model call. Return (answer, token counts)."""
    response = get_client().responses.parse(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        instructions=INSTRUCTIONS.format(schema=schema, notes=notes),
        input=messages[-4:],
        text_format=Answer,
    )
    return response.output_parsed, _token_usage(response)


def _token_usage(response):
    usage = response.usage
    if usage is None:
        return {}
    details = usage.input_tokens_details
    return {"input_tokens": usage.input_tokens,
            "cached_tokens": details.cached_tokens if details else 0,
            "output_tokens": usage.output_tokens}
