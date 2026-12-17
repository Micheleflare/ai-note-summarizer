"""Data models shared by every summarizer backend."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal

Priority = Literal["high", "medium", "low"]
Sentiment = Literal["positive", "neutral", "negative"]


@dataclass
class FollowUp:
    action: str
    due_in_days: int = 2
    priority: Priority = "medium"


@dataclass
class NoteSummary:
    summary: str
    key_points: list[str] = field(default_factory=list)
    client_needs: list[str] = field(default_factory=list)
    objections: list[str] = field(default_factory=list)
    amounts: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)
    follow_ups: list[FollowUp] = field(default_factory=list)
    sentiment: Sentiment = "neutral"
    engine: str = "rules"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict, engine: str) -> "NoteSummary":
        follow_ups = [
            FollowUp(
                action=str(f.get("action", "")).strip(),
                due_in_days=int(f.get("due_in_days", 2)),
                priority=f.get("priority", "medium")
                if f.get("priority") in ("high", "medium", "low")
                else "medium",
            )
            for f in data.get("follow_ups", [])
            if str(f.get("action", "")).strip()
        ]
        sentiment = data.get("sentiment", "neutral")
        if sentiment not in ("positive", "neutral", "negative"):
            sentiment = "neutral"
        return cls(
            summary=str(data.get("summary", "")).strip(),
            key_points=[str(x) for x in data.get("key_points", [])],
            client_needs=[str(x) for x in data.get("client_needs", [])],
            objections=[str(x) for x in data.get("objections", [])],
            amounts=[str(x) for x in data.get("amounts", [])],
            dates=[str(x) for x in data.get("dates", [])],
            follow_ups=follow_ups,
            sentiment=sentiment,
            engine=engine,
        )

    def to_markdown(self) -> str:
        lines = ["## Summary", "", self.summary, ""]

        def section(title: str, items: list[str]) -> None:
            if items:
                lines.extend([f"## {title}", ""])
                lines.extend(f"- {item}" for item in items)
                lines.append("")

        section("Key points", self.key_points)
        section("Client needs", self.client_needs)
        section("Objections", self.objections)
        section("Amounts mentioned", self.amounts)
        section("Dates mentioned", self.dates)
        if self.follow_ups:
            lines.extend(["## Suggested follow-ups", ""])
            for f in self.follow_ups:
                lines.append(
                    f"- [{f.priority.upper()}] {f.action} (within {f.due_in_days} day"
                    f"{'s' if f.due_in_days != 1 else ''})"
                )
            lines.append("")
        lines.append(f"_Sentiment: {self.sentiment} · engine: {self.engine}_")
        return "\n".join(lines).strip() + "\n"
