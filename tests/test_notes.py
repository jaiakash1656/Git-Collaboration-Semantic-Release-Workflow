"""Unit tests for the modular Notes CLI application."""

from __future__ import annotations

import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from notes_app.cli import main
from notes_app.models import Note, normalize_tags
from notes_app.storage import NoteStorage, StorageError
from notes_app.web import NotesHTTPServer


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

    def test_list_notes_filters_by_tag_and_lists_unique_tags(self) -> None:
        self.storage.add_note("CI Setup", tags=["ci", "git"])
        self.storage.add_note("Release Guide", tags=["release", "git"])

        git_notes = self.storage.list_notes(tag="GIT")
        self.assertEqual([note.title for note in git_notes], ["CI Setup", "Release Guide"])
        self.assertEqual(self.storage.list_tags(), ["ci", "git", "release"])

    def test_search_notes_by_keyword_and_tag(self) -> None:
        self.storage.add_note("Merge Guide", body="Resolve conflicts carefully", tags=["git"])
        self.storage.add_note("Tagging", body="Use annotated SemVer tags", tags=["release"])

        by_body = self.storage.search_notes("conflict")
        self.assertEqual([note.title for note in by_body], ["Merge Guide"])

        combined = self.storage.search_notes("tags", tag="release")
        self.assertEqual([note.title for note in combined], ["Tagging"])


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

    def test_cli_search_and_list_tag_filter(self) -> None:
        self.run_cli("add", "PR Workflow", "--body", "Open pull requests", "--tags", "git,pr")
        self.run_cli("add", "SemVer Notes", "--body", "Tag v0.2.0", "--tags", "release")

        code, out, _ = self.run_cli("list", "--tag", "pr")
        self.assertEqual(code, 0)
        self.assertIn("PR Workflow", out)
        self.assertNotIn("SemVer Notes", out)

        code, out, _ = self.run_cli("search", "pull")
        self.assertEqual(code, 0)
        self.assertIn("#1: PR Workflow", out)

        code, out, _ = self.run_cli("search", "nonexistent")
        self.assertEqual(code, 0)
        self.assertIn("No matching notes found.", out)


class StorageEdgeCaseTests(unittest.TestCase):
    """Tests for missing parent directories and corrupt JSON handling."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_save_auto_creates_missing_parent_directories(self) -> None:
        nested_db = self.root / "nested" / "data" / "notes.json"
        storage = NoteStorage(nested_db)

        note = storage.add_note("Nested Note", body="Auto-created parent dir")
        self.assertTrue(nested_db.exists())
        self.assertEqual(note.id, 1)
        self.assertEqual(len(storage.list_notes()), 1)

    def test_empty_file_returns_empty_note_list(self) -> None:
        db_path = self.root / "empty.json"
        db_path.write_text("   \n", encoding="utf-8")
        storage = NoteStorage(db_path)

        self.assertEqual(storage.list_notes(), [])

    def test_malformed_json_raises_storage_error_and_cli_reports_cleanly(self) -> None:
        db_path = self.root / "corrupt.json"
        db_path.write_text("{not valid json", encoding="utf-8")
        storage = NoteStorage(db_path)

        with self.assertRaises(StorageError):
            storage.load_notes()

        out = io.StringIO()
        err = io.StringIO()
        code = main(["--db", str(db_path), "list"], stdout=out, stderr=err)
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("Error: Corrupt notes JSON", err.getvalue())

    def test_non_list_json_raises_storage_error(self) -> None:
        db_path = self.root / "object.json"
        db_path.write_text('{"unexpected": true}', encoding="utf-8")
        storage = NoteStorage(db_path)

        with self.assertRaises(StorageError):
            storage.load_notes()


class DeleteAndStatsTests(unittest.TestCase):
    """Tests for note deletion and summary statistics."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "notes.json"
        self.storage = NoteStorage(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        code = main(["--db", str(self.db_path), *args], stdout=out, stderr=err)
        return code, out.getvalue(), err.getvalue()

    def test_delete_note_removes_target_and_handles_missing_id(self) -> None:
        first = self.storage.add_note("Keep", tags=["core"])
        second = self.storage.add_note("Remove", tags=["temp"])

        self.assertTrue(self.storage.delete_note(second.id))
        self.assertFalse(self.storage.delete_note(999))
        self.assertEqual([n.id for n in self.storage.list_notes()], [first.id])

    def test_get_stats_summarizes_counts_and_tags(self) -> None:
        self.storage.add_note("One", tags=["git", "ci"])
        self.storage.add_note("Two", tags=["git"])
        self.storage.add_note("Three")

        stats = self.storage.get_stats()
        self.assertEqual(stats["total_notes"], 3)
        self.assertEqual(stats["tagged_notes"], 2)
        self.assertEqual(stats["untagged_notes"], 1)
        self.assertEqual(stats["tag_counts"], {"ci": 1, "git": 2})
        self.assertIsNotNone(stats["latest_updated_at"])

    def test_cli_delete_and_stats_commands(self) -> None:
        self.run_cli("add", "Alpha", "--tags", "git")
        self.run_cli("add", "Beta")

        code, out, _ = self.run_cli("stats")
        self.assertEqual(code, 0)
        self.assertIn("Total notes:    2", out)
        self.assertIn("Tagged notes:   1", out)
        self.assertIn("Untagged notes: 1", out)
        self.assertIn("git (1)", out)

        code, out, _ = self.run_cli("delete", "2")
        self.assertEqual(code, 0)
        self.assertIn("Deleted note #2.", out)

        code, _, err = self.run_cli("delete", "2")
        self.assertEqual(code, 1)
        self.assertIn("Note #2 not found.", err)


class WebUiApiTests(unittest.TestCase):
    """Tests for the Notes web UI HTML and REST endpoints."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "notes.json"
        self.storage = NoteStorage(self.db_path)
        self.server = NotesHTTPServer(("127.0.0.1", 0), storage=self.storage, quiet=True)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def _request(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_serves_liquid_glass_html_page(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("Qevron Notes", html)
            self.assertIn("backdrop-filter", html)

    def test_crud_and_filter_endpoints(self) -> None:
        status, payload = self._request("POST", "/api/notes", {"title": "   "})
        self.assertEqual(status, 400)
        self.assertIn("blank", payload["error"])

        status, created = self._request(
            "POST",
            "/api/notes",
            {"title": "Glass UI", "body": "Qevron Astro layout", "tags": "ui,glass"},
        )
        self.assertEqual(status, 201)
        note_id = created["note"]["id"]

        status, listed = self._request("GET", "/api/notes?q=Qevron&tag=glass")
        self.assertEqual(status, 200)
        self.assertEqual(len(listed["notes"]), 1)
        self.assertEqual(listed["stats"]["total_notes"], 1)

        status, deleted = self._request("DELETE", f"/api/notes/{note_id}")
        self.assertEqual(status, 200)
        self.assertEqual(deleted["deleted"], note_id)

        status, missing = self._request("DELETE", f"/api/notes/{note_id}")
        self.assertEqual(status, 404)
        self.assertIn("not found", missing["error"])


if __name__ == "__main__":
    unittest.main()
