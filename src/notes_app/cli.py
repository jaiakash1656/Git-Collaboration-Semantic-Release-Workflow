"""Command-line interface for the modular Notes CLI application."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence, TextIO

from .models import Note
from .storage import DEFAULT_DB_PATH, NoteStorage, StorageError


def resolve_db_path(explicit_path: str | None) -> Path:
    """Resolve the database path from CLI flag, environment, or default."""
    if explicit_path:
        return Path(explicit_path)
    env_path = os.environ.get("NOTES_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def parse_tags(raw_tags: str | None) -> list[str]:
    """Parse a comma-separated tag list into individual tag strings."""
    if not raw_tags:
        return []
    return [part.strip() for part in raw_tags.split(",") if part.strip()]


def format_note_summary(note: Note) -> str:
    """Format a compact single-line summary for a note."""
    tags_label = f" [{', '.join(note.tags)}]" if note.tags else ""
    return f"#{note.id}: {note.title}{tags_label}"


def format_note_detail(note: Note) -> str:
    """Format full multi-line details for a note."""
    tags_value = ", ".join(note.tags) if note.tags else "(none)"
    lines = [
        f"ID:         {note.id}",
        f"Title:      {note.title}",
        f"Tags:       {tags_value}",
        f"Created At: {note.created_at}",
        f"Updated At: {note.updated_at}",
    ]
    if note.body:
        lines.extend(["", note.body])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build and configure the argument parser for the Notes CLI."""
    parser = argparse.ArgumentParser(
        prog="notes",
        description="Modular Notes CLI Application",
    )
    parser.add_argument(
        "--db",
        help="Path to the JSON notes database file.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new note.")
    add_parser.add_argument("title", help="Title of the note.")
    add_parser.add_argument("--body", default="", help="Optional note body text.")
    add_parser.add_argument(
        "--tags",
        default="",
        help="Comma-separated list of tags (e.g. git,workflow).",
    )

    list_parser = subparsers.add_parser("list", help="List saved notes.")
    list_parser.add_argument("--tag", default=None, help="Filter notes by tag.")

    show_parser = subparsers.add_parser("show", help="Show full details of a note.")
    show_parser.add_argument("note_id", type=int, help="Numeric ID of the note.")

    search_parser = subparsers.add_parser(
        "search",
        help="Search notes by keyword and optional tag.",
    )
    search_parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="Keyword to match in note title or body.",
    )
    search_parser.add_argument("--tag", default=None, help="Filter matches by tag.")

    delete_parser = subparsers.add_parser("delete", help="Delete a note by ID.")
    delete_parser.add_argument("note_id", type=int, help="Numeric ID of the note.")

    subparsers.add_parser("stats", help="Display summary statistics for saved notes.")

    ui_parser = subparsers.add_parser("ui", help="Launch the Liquid Glass web UI.")
    ui_parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    ui_parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765).")
    ui_parser.add_argument("--no-open", action="store_true", help="Do not open browser automatically.")

    return parser


def main(
    argv: Sequence[str] | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """Run the Notes CLI entry point and return an exit status code."""
    out = stdout or sys.stdout
    err = stderr or sys.stderr
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    storage = NoteStorage(resolve_db_path(args.db))

    try:
        if args.command == "add":
            title = args.title.strip()
            if not title:
                print("Error: Note title cannot be blank.", file=err)
                return 2
            note = storage.add_note(
                title=title,
                body=args.body,
                tags=parse_tags(args.tags),
            )
            print(f"Created note #{note.id}: {note.title}", file=out)
            return 0

        if args.command == "list":
            notes = storage.list_notes(tag=args.tag)
            if not notes:
                print("No notes found.", file=out)
                return 0
            for note in notes:
                print(format_note_summary(note), file=out)
            return 0

        if args.command == "show":
            note = storage.get_note(args.note_id)
            if note is None:
                print(f"Note #{args.note_id} not found.", file=err)
                return 1
            print(format_note_detail(note), file=out)
            return 0

        if args.command == "search":
            matches = storage.search_notes(query=args.query, tag=args.tag)
            if not matches:
                print("No matching notes found.", file=out)
                return 0
            for note in matches:
                print(format_note_summary(note), file=out)
            return 0

        if args.command == "delete":
            deleted = storage.delete_note(args.note_id)
            if not deleted:
                print(f"Note #{args.note_id} not found.", file=err)
                return 1
            print(f"Deleted note #{args.note_id}.", file=out)
            return 0

        if args.command == "stats":
            stats = storage.get_stats()
            print(f"Total notes:    {stats['total_notes']}", file=out)
            print(f"Tagged notes:   {stats['tagged_notes']}", file=out)
            print(f"Untagged notes: {stats['untagged_notes']}", file=out)
            if stats["tag_counts"]:
                tag_summary = ", ".join(
                    f"{tag} ({count})" for tag, count in stats["tag_counts"].items()
                )
                print(f"Tags:           {tag_summary}", file=out)
            else:
                print("Tags:           (none)", file=out)
            return 0

        if args.command == "ui":
            from .web import run_server

            run_server(
                db_path=storage.path,
                host=args.host,
                port=args.port,
                open_browser=not args.no_open,
            )
            return 0
    except StorageError as exc:
        print(f"Error: {exc}", file=err)
        return 1

    parser.print_help(file=err)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
