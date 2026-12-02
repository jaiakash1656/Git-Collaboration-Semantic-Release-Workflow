"""Lightweight HTTP server and REST API for the Notes CLI web UI."""

from __future__ import annotations

import argparse
import json
import os
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import parse_qs, urlparse

from .storage import DEFAULT_DB_PATH, NoteStorage, StorageError

STATIC_DIR = Path(__file__).resolve().parent / "static"


class NotesHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer bound to a NoteStorage instance."""

    def __init__(
        self,
        server_address: tuple[str, int],
        storage: NoteStorage,
        quiet: bool = False,
    ) -> None:
        self.storage = storage
        self.quiet = quiet
        super().__init__(server_address, NotesRequestHandler)


class NotesRequestHandler(BaseHTTPRequestHandler):
    """Serves the Qevron-Astro Liquid Glass UI and JSON notes API."""

    server: NotesHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        if not getattr(self.server, "quiet", False):
            super().log_message(format, *args)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_path: Path) -> None:
        if not html_path.exists():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "UI asset not found."})
            return
        body = html_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object.")
        return data

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send_html(STATIC_DIR / "index.html")
            return

        if parsed.path == "/api/notes":
            params = parse_qs(parsed.query)
            query = params.get("q", [""])[0]
            tag_raw = params.get("tag", [""])[0].strip()
            tag = tag_raw or None
            try:
                notes = self.server.storage.search_notes(query=query, tag=tag)
                stats = self.server.storage.get_stats()
                tags = self.server.storage.list_tags()
            except StorageError as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return
            self._send_json(
                HTTPStatus.OK,
                {
                    "notes": [note.to_dict() for note in notes],
                    "stats": stats,
                    "tags": tags,
                },
            )
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/notes":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return

        try:
            payload = self._read_json_body()
        except (json.JSONDecodeError, ValueError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid JSON: {exc}"})
            return

        title = str(payload.get("title", "")).strip()
        if not title:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Note title cannot be blank."},
            )
            return

        body = str(payload.get("body", ""))
        raw_tags = payload.get("tags", [])
        if isinstance(raw_tags, str):
            tags = [part.strip() for part in raw_tags.split(",") if part.strip()]
        elif isinstance(raw_tags, list):
            tags = [str(part).strip() for part in raw_tags if str(part).strip()]
        else:
            tags = []

        try:
            note = self.server.storage.add_note(title=title, body=body, tags=tags)
        except StorageError as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.CREATED, {"note": note.to_dict()})

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        prefix = "/api/notes/"
        if not parsed.path.startswith(prefix):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return

        raw_id = parsed.path[len(prefix) :].strip("/")
        try:
            note_id = int(raw_id)
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid note ID."})
            return

        try:
            deleted = self.server.storage.delete_note(note_id)
        except StorageError as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        if not deleted:
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": f"Note #{note_id} not found."},
            )
            return

        self._send_json(HTTPStatus.OK, {"deleted": note_id})


def run_server(
    db_path: Path | str = DEFAULT_DB_PATH,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = False,
) -> None:
    """Start the local Notes web UI server."""
    storage = NoteStorage(db_path)
    server = NotesHTTPServer((host, port), storage=storage)
    url = f"http://{host}:{server.server_port}"
    print(f"Notes UI running at {url} (db: {storage.path})")
    print("Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Notes UI server.")
    finally:
        server.server_close()


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for launching the Notes web UI directly."""
    parser = argparse.ArgumentParser(description="Launch the Notes web UI.")
    parser.add_argument("--db", help="Path to the JSON notes database file.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765).")
    parser.add_argument("--no-open", action="store_true", help="Do not open a browser tab automatically.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    db_path = Path(args.db) if args.db else Path(os.environ.get("NOTES_DB_PATH") or DEFAULT_DB_PATH)
    run_server(db_path=db_path, host=args.host, port=args.port, open_browser=not args.no_open)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
