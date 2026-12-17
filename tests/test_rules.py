from pathlib import Path

import pytest

import notesum
from notesum import rules

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def load(name: str) -> str:
    return (SAMPLES / name).read_text(encoding="utf-8")


def test_extracts_amounts_and_dates():
    result = rules.summarize(load("funding_call.txt"))
    assert "$85K/month" in result.amounts
    assert "$4,760/month" in result.amounts
    assert "$150K" in result.amounts
    assert any("Tuesday" in d for d in result.dates)


def test_finds_objection_and_needs():
    result = rules.summarize(load("funding_call.txt"))
    assert any("bad experience" in o for o in result.objections)
    assert any("3rd location" in n for n in result.client_needs)


def test_follow_ups_include_commitments_and_objection():
    result = rules.summarize(load("funding_call.txt"))
    actions = " ".join(f.action for f in result.follow_ups)
    assert "SBA 7(a)" in actions
    assert any(f.priority == "high" and "concern" in f.action for f in result.follow_ups)


def test_urgent_follow_up_is_high_priority():
    result = rules.summarize(load("insurance_renewal.txt"))
    tomorrow = [f for f in result.follow_ups if "tomorrow" in f.action.lower()]
    assert tomorrow and tomorrow[0].priority == "high" and tomorrow[0].due_in_days == 1


def test_negative_sentiment_on_upset_client():
    result = rules.summarize(load("insurance_renewal.txt"))
    assert result.sentiment == "negative"


def test_empty_note_rejected():
    with pytest.raises(ValueError):
        rules.summarize("   ")


def test_markdown_render_has_sections():
    md = rules.summarize(load("insurance_renewal.txt")).to_markdown()
    assert md.startswith("## Summary")
    assert "## Suggested follow-ups" in md


def test_auto_engine_without_key_uses_rules(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert notesum.summarize(load("funding_call.txt")).engine == "rules"


def test_unknown_engine_rejected():
    with pytest.raises(ValueError):
        notesum.summarize("hello there", engine="gpt")
