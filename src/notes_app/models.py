"""Data models for the modular Notes CLI application."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable


def utc_now_iso() -> str:
    """Return the current UTC timestamp as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize_tags(tags: Iterable[str] | None) -> list[str]:
    """Normalize tags by stripping whitespace, lowercasing, and deduplicating."""
    if not tags:
        return []
    seen: set[str] = set()
    normalized: list[str] = []
    for raw_tag in tags:
        cleaned = raw_tag.strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            normalized.append(cleaned)
    return normalized


@dataclass
class Note:
    """Represents a single note persisted by the CLI application."""

    id: int
    title: str
    body: str = ""
    tags: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.tags = normalize_tags(self.tags)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the note to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "body": self.body,
            "tags": list(self.tags),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Note:
        """Deserialize a note from a dictionary."""
        return cls(
            id=int(data["id"]),
            title=str(data["title"]),
            body=str(data.get("body", "")),
            tags=list(data.get("tags", [])),
            created_at=str(data.get("created_at") or utc_now_iso()),
            updated_at=str(data.get("updated_at") or utc_now_iso()),
        )
