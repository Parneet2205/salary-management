"""Optional reader for questions the rules cannot parse. Off unless ANTHROPIC_API_KEY is set.

The model sees the question and the lists of valid values, never a salary or a name from the
database. It returns a QueryPlan, so it chooses what to look up but cannot state a number.
"""

import logging
import os

from pydantic import BaseModel, ValidationError

from app.schemas.ask import QueryPlan

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-opus-5-5"
TIMEOUT_SECONDS = 20.0
MAX_TOKENS = 4_000

INSTRUCTIONS = """\
You translate an HR manager's question about pay at ACME into a query plan.
Salaries are yearly base pay, compared in US dollars.
Set `plan` to null if the plan cannot express the question exactly: a country, department or job
title that is not in the allowed values, or a topic such as gender, tenure, bonuses, pay history
or market rates. A wrong plan is worse than no plan.
Use `filters.q` only for a person's name."""


class Reading(BaseModel):
    plan: QueryPlan | None


def read_question(question: str) -> QueryPlan | None:
    """Return a plan, or None if the LLM is not configured or cannot help."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic  # takes over a second to load, so only pay for it when it is used

    client = anthropic.Anthropic(timeout=TIMEOUT_SECONDS, max_retries=1)
    try:
        response = client.beta.messages.parse(
            model=os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL),
            max_tokens=MAX_TOKENS,
            system=INSTRUCTIONS,
            messages=[{"role": "user", "content": question}],
            output_config={"effort": "low"},
            output_format=Reading,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except (anthropic.APIError, ValidationError):
        logger.exception("The LLM could not read a question")
        return None
    return response.parsed_output.plan if response.parsed_output else None
