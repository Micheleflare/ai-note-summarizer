"""Claude-powered summarizer.

Sends the note to the Anthropic Messages API and asks for strict JSON that
maps onto NoteSummary. If no API key is set, or the call fails, the caller
falls back to the offline rule-based engine.
"""

from __future__ import annotations

import json
import os
import re

from .models import NoteSummary

DEFAULT_MODEL = os.environ.get("NOTESUM_MODEL", "claude-haiku-5-5")

SYSTEM_PROMPT = """You are an assistant for a sales rep in insurance and business financing.
Summarize the rep's raw call notes for their CRM. Be factual: use only what the notes say.

Reply with ONE JSON object and nothing else, with these keys:
- "summary": 2-3 sentence plain-English recap
- "key_points": list of short strings
- "client_needs": list of what the client wants or needs
- "objections": list of concerns or pushback the client raised
- "amounts": list of money amounts mentioned, as written
- "dates": list of dates or deadlines mentioned, as written
- "follow_ups": list of {"action": str, "due_in_days": int, "priority": "high"|"medium"|"low"}
  ordered by priority, each a concrete next step for the rep
- "sentiment": "positive" | "neutral" | "negative"
Use empty lists when the notes say nothing for a key."""


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _extract_json(text: str) -> dict:
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model reply contained no JSON object")
    return json.loads(text[start : end + 1])


def summarize(text: str, model: str | None = None, client=None) -> NoteSummary:
    if not text or not text.strip():
        raise ValueError("Note text is empty")
    if client is None:
        import anthropic  # imported lazily so offline use needs no SDK

        client = anthropic.Anthropic()

    response = client.messages.create(
        model=model or DEFAULT_MODEL,
        max_tokens=1200,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Call notes:\n\n{text.strip()}"}],
    )
    reply = "".join(
        block.text for block in response.content if getattr(block, "type", "") == "text"
    )
    return NoteSummary.from_dict(_extract_json(reply), engine=f"claude:{model or DEFAULT_MODEL}")
