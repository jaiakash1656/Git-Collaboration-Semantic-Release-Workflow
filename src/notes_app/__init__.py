"""Modular Notes CLI application package."""

from .models import Note
from .storage import DEFAULT_DB_PATH, NoteStorage, StorageError

__all__ = ["DEFAULT_DB_PATH", "Note", "NoteStorage", "StorageError"]
