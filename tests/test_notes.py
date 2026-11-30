"""Unit tests for the modular Notes CLI application."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from notes_app.cli import main
from notes_app.models import Note, normalize_tags
from notes_app.storage import NoteStorage


class NoteModelTests(unittest.TestCase):
    """Tests for the Note dataclass and tag normalization."""

    def test_normalize_tags_strips_lowercases_and_deduplicates(self) -> None:
        tags = normalize_tags([" Git ", "workflow", "git", "", "Release"])
        self.assertEqual(tags, ["git", "workflow", "release"])

    def test_note_roundtrip_serialization(self) -> None:
        note = Note(
            id=1,
            title="Plan Release",
            body="Tag v0.1.0 on main",
            tags=["Git", "release", "git"],
            created_at="2026-11-30T10:00:00+00:00",
            updated_at="2026-11-30T10:00:00+00:00",
        )
        restored = Note.from_dict(note.to_dict())
        self.assertEqual(restored, note)


class NoteStorageTests(unittest.TestCase):
    """Tests for NoteStorage persistence operations."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "notes.json"
        self.storage = NoteStorage(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_add_list_and_get_note(self) -> None:
        first = self.storage.add_note("First Note", body="Hello", tags=["git", "ci"])
        second = self.storage.add_note("Second Note", tags=["docs"])

        self.assertEqual(first.id, 1)
        self.assertEqual(second.id, 2)

        listed = self.storage.list_notes()
        self.assertEqual([note.title for note in listed], ["First Note", "Second Note"])

        fetched = self.storage.get_note(2)
        self.assertIsNotNone(fetched)
        assert fetched is not None
        self.assertEqual(fetched.title, "Second Note")
        self.assertEqual(fetched.tags, ["docs"])

    def test_get_note_returns_none_for_unknown_id(self) -> None:
        self.assertIsNone(self.storage.get_note(99))


class NoteCliTests(unittest.TestCase):
    """Tests for the Notes CLI commands."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "notes.json"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        code = main(["--db", str(self.db_path), *args], stdout=out, stderr=err)
        return code, out.getvalue(), err.getvalue()

    def test_cli_add_list_and_show_flow(self) -> None:
        code, out, err = self.run_cli(
            "add",
            "Branch Strategy",
            "--body",
            "Use feature branches",
            "--tags",
            "git,workflow",
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("Created note #1: Branch Strategy", out)

        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("#1: Branch Strategy [git, workflow]", out)

        code, out, _ = self.run_cli("show", "1")
        self.assertEqual(code, 0)
        self.assertIn("Title:      Branch Strategy", out)
        self.assertIn("Use feature branches", out)

    def test_cli_list_empty_and_show_missing(self) -> None:
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("No notes found.", out)

        code, _, err = self.run_cli("show", "42")
        self.assertEqual(code, 1)
        self.assertIn("Note #42 not found.", err)

    def test_cli_add_rejects_blank_and_whitespace_titles(self) -> None:
        for invalid_title in ("", "   \t  "):
            with self.subTest(title=repr(invalid_title)):
                code, out, err = self.run_cli("add", invalid_title)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("Note title cannot be blank.", err)

        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("No notes found.", out)


if __name__ == "__main__":
    unittest.main()
