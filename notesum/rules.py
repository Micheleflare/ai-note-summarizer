"""Offline, rule-based summarizer.

Works with no API key, so the tool is always usable and the tests are
deterministic. It pulls out money amounts, dates, objections, needs and
commitments with regular expressions and keyword lists.
"""

from __future__ import annotations

import re

from .models import FollowUp, NoteSummary

MONEY = re.compile(
    r"\$\s?\d[\d,]*(?:\.\d+)?\s?(?:[kKmM]\b|million|thousand)?(?:\s?(?:/|per)\s?(?:month|mo|year|yr|week|wk)\b)?"
)
DATE = re.compile(
    r"\b(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?"
    r"|\d{1,2}/\d{1,2}(?:/\d{2,4})?"
    r"|(?:next|this|by|on)\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    r"|tomorrow|today|end of (?:the )?(?:week|month))\b",
    re.IGNORECASE,
)

OBJECTION_CUES = (
    "too expensive", "too high", "can't afford", "cannot afford", "not sure",
    "worried", "concerned", "concern", "hesitant", "think about it",
    "talk to my", "check with", "competitor", "cheaper", "already have",
    "not interested", "bad experience", "don't trust",
)
NEED_CUES = (
    "needs", "need", "wants", "looking for", "interested in", "would like",
    "goal", "trying to", "has to", "must",
)
COMMIT_CUES = (
    "will send", "send", "call back", "follow up", "follow-up", "schedule",
    "set up", "email", "get back", "quote", "proposal", "statements",
    "application", "docs", "documents", "sign",
)
POSITIVE = ("great", "happy", "excited", "interested", "ready", "agreed", "love", "good fit")
NEGATIVE = ("angry", "upset", "frustrated", "not interested", "cancel", "complain", "unhappy")

URGENT = ("asap", "urgent", "today", "tomorrow", "deadline", "expires", "expiring")


def _sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text.strip())
    parts = re.split(r"(?<=[.!?])\s+|\s*[\n;]\s*|\s+-\s+", text)
    return [p.strip(" -•*") for p in parts if len(p.strip(" -•*")) > 3]


def _contains(sentence: str, cues: tuple[str, ...]) -> bool:
    low = sentence.lower()
    return any(re.search(rf"\b{re.escape(c)}\b", low) for c in cues)


def _unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for item in items:
        key = item.lower().strip()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


def _to_action(sentence: str) -> str:
    s = sentence.rstrip(".")
    s = re.sub(r"^(i|we|rep|agent)\s+(will|'ll|to)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^(he|she|they|client|customer)\s+(will|to)\s+", "Confirm client will ", s, flags=re.IGNORECASE)
    return s[0].upper() + s[1:] if s else s


def summarize(text: str) -> NoteSummary:
    if not text or not text.strip():
        raise ValueError("Note text is empty")

    sentences = _sentences(text)
    amounts = _unique(m.group(0).strip() for m in MONEY.finditer(text))
    dates = _unique(m.group(0).strip() for m in DATE.finditer(text))

    objections = _unique([s for s in sentences if _contains(s, OBJECTION_CUES)])
    needs = _unique(
        [s for s in sentences if _contains(s, NEED_CUES) and s not in objections]
    )
    commitments = [s for s in sentences if _contains(s, COMMIT_CUES)]

    follow_ups: list[FollowUp] = []
    for s in commitments[:5]:
        urgent = _contains(s, URGENT)
        follow_ups.append(
            FollowUp(
                action=_to_action(s),
                due_in_days=1 if urgent else 2,
                priority="high" if urgent else "medium",
            )
        )
    if objections:
        follow_ups.append(
            FollowUp(
                action="Address the client's concern: " + objections[0].rstrip("."),
                due_in_days=2,
                priority="high",
            )
        )
    if not follow_ups:
        follow_ups.append(FollowUp(action="Send a recap email of this conversation", due_in_days=1))

    low = text.lower()
    pos = sum(low.count(w) for w in POSITIVE)
    neg = sum(low.count(w) for w in NEGATIVE) + len(objections)
    sentiment = "positive" if pos > neg else "negative" if neg > pos else "neutral"

    # Lead with the sentences that carry the most signal.
    def score(s: str) -> int:
        return (
            2 * bool(MONEY.search(s))
            + bool(DATE.search(s))
            + _contains(s, NEED_CUES)
            + _contains(s, COMMIT_CUES)
        )

    ranked = sorted(sentences, key=score, reverse=True)
    key_points = [s.rstrip(".") for s in ranked[:4] if score(s) > 0] or [
        s.rstrip(".") for s in sentences[:3]
    ]
    summary = " ".join(s if s.endswith((".", "!", "?")) else s + "." for s in sentences[:2])

    return NoteSummary(
        summary=summary,
        key_points=key_points,
        client_needs=[n.rstrip(".") for n in needs[:4]],
        objections=[o.rstrip(".") for o in objections[:4]],
        amounts=amounts,
        dates=dates,
        follow_ups=follow_ups,
        sentiment=sentiment,
        engine="rules",
    )
