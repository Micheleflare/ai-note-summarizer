"""notesum: turn messy sales call notes into CRM-ready summaries and follow-ups."""

from __future__ import annotations

import logging

from . import llm, rules
from .models import FollowUp, NoteSummary

__all__ = ["summarize", "NoteSummary", "FollowUp"]
__version__ = "1.0.0"

log = logging.getLogger(__name__)


def summarize(text: str, engine: str = "auto", model: str | None = None) -> NoteSummary:
    """Summarize call notes.

    engine: "auto" uses Claude when ANTHROPIC_API_KEY is set and falls back to
    the offline rules engine on any API error; "claude" forces the API;
    "rules" forces offline mode.
    """
    if engine not in ("auto", "claude", "rules"):
        raise ValueError(f"Unknown engine: {engine}")
    if engine == "rules" or (engine == "auto" and not llm.available()):
        return rules.summarize(text)
    try:
        return llm.summarize(text, model=model)
    except ValueError:
        raise
    except Exception as exc:  # network, auth, malformed reply
        if engine == "claude":
            raise
        log.warning("Claude call failed (%s); using offline engine", exc)
        return rules.summarize(text)
