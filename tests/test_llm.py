import json
from types import SimpleNamespace

import pytest

import notesum
from notesum import llm


class FakeClient:
    """Stands in for anthropic.Anthropic so tests never hit the network."""

    def __init__(self, reply: str = "", error: Exception | None = None):
        self.reply, self.error, self.calls = reply, error, []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.reply)])


REPLY = {
    "summary": "Owner wants $150K for a third location.",
    "key_points": ["4 years in business"],
    "client_needs": ["$150K buildout"],
    "objections": ["Bad experience with daily payments"],
    "amounts": ["$150K"],
    "dates": ["next Tuesday"],
    "follow_ups": [
        {"action": "Send SBA options", "due_in_days": 3, "priority": "high"},
        {"action": "", "due_in_days": 1, "priority": "low"},
    ],
    "sentiment": "positive",
}


def test_parses_json_reply():
    client = FakeClient(json.dumps(REPLY))
    result = llm.summarize("notes", model="test-model", client=client)
    assert result.summary.startswith("Owner wants")
    assert result.engine == "claude:test-model"
    assert len(result.follow_ups) == 1  # blank action dropped
    assert client.calls[0]["model"] == "test-model"


def test_parses_fenced_json_and_bad_values():
    reply = dict(REPLY, sentiment="ecstatic")
    reply["follow_ups"] = [{"action": "Call", "priority": "urgent"}]
    client = FakeClient("Here you go:\n```json\n" + json.dumps(reply) + "\n```")
    result = llm.summarize("notes", client=client)
    assert result.sentiment == "neutral"
    assert result.follow_ups[0].priority == "medium"


def test_reply_without_json_raises():
    with pytest.raises(ValueError):
        llm.summarize("notes", client=FakeClient("Sorry, I can't help."))


def test_auto_falls_back_on_api_error(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(
        llm, "summarize", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down"))
    )
    assert notesum.summarize("I will send the quote tomorrow.").engine == "rules"


def test_forced_claude_engine_surfaces_errors(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(
        llm, "summarize", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down"))
    )
    with pytest.raises(RuntimeError):
        notesum.summarize("notes", engine="claude")
