"""Claude-based triage with structured output, so every answer fits the Triage schema."""
from __future__ import annotations

import logging
import os

from .models import POLICY, Ticket, Triage

log = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-opus-5-6"

SYSTEM = f"""You triage IT support tickets for a mid-sized Finnish company's service desk.
For each ticket decide category, priority and team using this policy, write a one-line summary,
a one-sentence reason naming the deciding fact, and a short, friendly first reply to the user in
the ticket's language. The reply must not promise fixes or times you can't know; ask for the one
piece of information the team will need first, if any. Never ask for passwords.

{POLICY}"""


class TriageError(Exception):
    pass


class ClaudeTriager:
    def __init__(self, model: str | None = None, client=None):
        import anthropic

        self._anthropic = anthropic
        self.model = model or os.environ.get("TRIAGE_MODEL", DEFAULT_MODEL)
        self.client = client or anthropic.Anthropic()

    def triage(self, ticket: Ticket) -> Triage:
        anthropic = self._anthropic
        try:
            response = self.client.beta.messages.parse(
                model=self.model,
                max_tokens=3000,
                output_config={"effort": "low"},
                # If a request is ever declined, the API retries it on a fallback model.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                # Same policy for every ticket, so it is cached across calls.
                system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": f"Subject: {ticket.subject}\n\n{ticket.body}"}],
                output_format=Triage,
            )
        except anthropic.RateLimitError as exc:
            raise TriageError("rate limited") from exc
        except anthropic.APIStatusError as exc:
            raise TriageError(f"API error {exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:
            raise TriageError("could not reach the Claude API") from exc
        except ValueError as exc:  # cut-off JSON failing validation
            raise TriageError(f"unreadable answer: {exc}") from exc

        if response.stop_reason != "end_turn" or response.parsed_output is None:
            raise TriageError(f"no answer ({response.stop_reason})")
        result: Triage = response.parsed_output
        # Safety rule enforced in code, not only in the prompt.
        if result.category.value == "security" or result.priority.value == "P1":
            result.needs_human_review = True
        return result
