"""JSON persistence layer for the Notes CLI application."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .models import Note

DEFAULT_DB_PATH = Path.home() / ".notes_app" / "notes.json"


class NoteStorage:
    """Persist and query Note records stored in a JSON file."""

    def __init__(self, path: Path | str = DEFAULT_DB_PATH) -> None:
        self.path = Path(path)

    def load_notes(self) -> list[Note]:
        """Load all notes from the JSON store."""
        if not self.path.exists():
            return []
        raw = self.path.read_text(encoding="utf-8")
        data = json.loads(raw)
        return [Note.from_dict(item) for item in data]

    def save_notes(self, notes: list[Note]) -> None:
        """Write the full list of notes to the JSON store."""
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

    def list_notes(self) -> list[Note]:
        """Return all stored notes ordered by ID."""
        return sorted(self.load_notes(), key=lambda note: note.id)

    def get_note(self, note_id: int) -> Note | None:
        """Return a single note by ID, or None if not found."""
        for note in self.load_notes():
            if note.id == note_id:
                return note
        return None


__all__ = ["DEFAULT_DB_PATH", "NoteStorage"]
