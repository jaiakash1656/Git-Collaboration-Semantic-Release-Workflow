"""JSON persistence layer for the Notes CLI application."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .models import Note

DEFAULT_DB_PATH = Path.home() / ".notes_app" / "notes.json"


class StorageError(ValueError):
    """Raised when the notes JSON storage file is malformed or unreadable."""


class NoteStorage:
    """Persist and query Note records stored in a JSON file."""

    def __init__(self, path: Path | str = DEFAULT_DB_PATH) -> None:
        self.path = Path(path)

    def load_notes(self) -> list[Note]:
        """Load all notes from the JSON store."""
        if not self.path.exists():
            return []
        raw = self.path.read_text(encoding="utf-8")
        if not raw.strip():
            return []
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"Corrupt notes JSON in '{self.path}': {exc.msg}"
            ) from exc
        if not isinstance(data, list):
            raise StorageError(
                f"Corrupt notes JSON in '{self.path}': expected a JSON list."
            )
        notes: list[Note] = []
        for item in data:
            if not isinstance(item, dict):
                raise StorageError(
                    f"Invalid note entry in '{self.path}': expected an object."
                )
            try:
                notes.append(Note.from_dict(item))
            except (KeyError, TypeError, ValueError) as exc:
                raise StorageError(
                    f"Invalid note record in '{self.path}': {exc}"
                ) from exc
        return notes

    def save_notes(self, notes: list[Note]) -> None:
        """Write the full list of notes to the JSON store, creating parent dirs."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [note.to_dict() for note in notes]
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def _next_id(self, notes: list[Note]) -> int:
        if not notes:
            return 1
        return max(note.id for note in notes) + 1

    def add_note(
        self,
        title: str,
        body: str = "",
        tags: Iterable[str] | None = None,
    ) -> Note:
        """Create and persist a new note."""
        notes = self.load_notes()
        note = Note(
            id=self._next_id(notes),
            title=title,
            body=body,
            tags=list(tags) if tags else [],
        )
        notes.append(note)
        self.save_notes(notes)
        return note

    def list_notes(self, tag: str | None = None) -> list[Note]:
        """Return stored notes ordered by ID, optionally filtered by tag."""
        notes = sorted(self.load_notes(), key=lambda note: note.id)
        if tag is None:
            return notes
        target = tag.strip().lower()
        return [note for note in notes if target in note.tags]

    def get_note(self, note_id: int) -> Note | None:
        """Return a single note by ID, or None if not found."""
        for note in self.load_notes():
            if note.id == note_id:
                return note
        return None

    def search_notes(self, query: str = "", tag: str | None = None) -> list[Note]:
        """Search notes by case-insensitive keyword in title/body and optional tag."""
        needle = query.strip().lower()
        candidates = self.list_notes(tag=tag)
        if not needle:
            return candidates
        return [
            note
            for note in candidates
            if needle in note.title.lower() or needle in note.body.lower()
        ]

    def list_tags(self) -> list[str]:
        """Return a sorted list of unique tags used across all notes."""
        unique_tags = {tag for note in self.load_notes() for tag in note.tags}
        return sorted(unique_tags)

    def delete_note(self, note_id: int) -> bool:
        """Delete a note by ID. Returns True if deleted, False if not found."""
        notes = self.load_notes()
        remaining = [note for note in notes if note.id != note_id]
        if len(remaining) == len(notes):
            return False
        self.save_notes(remaining)
        return True

    def get_stats(self) -> dict[str, Any]:
        """Compute summary statistics across all stored notes."""
        notes = self.load_notes()
        tag_counts: dict[str, int] = {}
        tagged_notes = 0
        for note in notes:
            if note.tags:
                tagged_notes += 1
            for tag in note.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        latest_updated = max((note.updated_at for note in notes), default=None)
        return {
            "total_notes": len(notes),
            "tagged_notes": tagged_notes,
            "untagged_notes": len(notes) - tagged_notes,
            "tag_counts": dict(sorted(tag_counts.items())),
            "latest_updated_at": latest_updated,
        }


__all__ = ["DEFAULT_DB_PATH", "NoteStorage", "StorageError"]
