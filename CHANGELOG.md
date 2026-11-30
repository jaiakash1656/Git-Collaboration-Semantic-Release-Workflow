# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-11-30

### Added
- **Git Collaboration Handbook** in [`README.md`](README.md) covering branching conventions, Conventional Commits, PR review workflow, conflict resolution, branch protection, and SemVer release checklist ([#5](https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/pull/5)).
- **Merge Conflict Post-Mortem** in [`docs/merge-conflict-resolution.md`](docs/merge-conflict-resolution.md) documenting the parallel-branch conflict between PR #3 and PR #4.
- **Release Changelog** (`CHANGELOG.md`) covering `v0.1.0` through `v1.0.0`.

## [0.2.0] - 2026-11-30

### Added
- Keyword search (`search [query] [--tag TAG]`) and tag filtering (`list --tag TAG`) in `NoteStorage` and CLI ([#3](https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/pull/3)).
- Note deletion (`delete <note_id>`) and summary statistics (`stats`) in `NoteStorage` and CLI ([#4](https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/pull/4)).
- Unit tests for search, tag filtering, deletion, and summary statistics (17 total tests passing).

### Fixed
- Resolved parallel-branch merge conflicts in `src/notes_app/storage.py` and `src/notes_app/cli.py` (`c0444e3`) in [#4](https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/pull/4).

## [0.1.1] - 2026-11-30

### Fixed
- Auto-created missing parent directories before writing `notes.json` ([#2](https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/pull/2)).
- Handled empty files gracefully and raised descriptive `StorageError` exceptions on malformed or non-list JSON, with clean CLI error reporting (`99185b2`).
- Added edge-case unit tests in `StorageEdgeCaseTests` (`8d2f351`).

## [0.1.0] - 2026-11-30

### Added
- Core modular Notes CLI package (`src/notes_app/`) with `Note` dataclass (`models.py`), JSON persistence (`storage.py`), and `add`/`list`/`show` CLI commands (`cli.py`) ([#1](https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/pull/1)).
- Unit test suite (`tests/test_notes.py`) covering models, storage, and CLI workflows.

### Fixed
- Rejected blank and whitespace-only note titles in the CLI `add` command per PR #1 peer review feedback (`39e26f8`).

[1.0.0]: https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/compare/v0.2.0...v1.0.0
[0.2.0]: https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/jaiakash1656/Git-Collaboration-Semantic-Release-Workflow/releases/tag/v0.1.0
