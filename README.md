# Git Collaboration & Semantic Release Workflow — Modular Notes CLI

A reference Python project demonstrating a production-grade team Git collaboration workflow—standardized repository layout, Conventional Commits, feature/fix/docs branching, Pull Request peer reviews, realistic merge conflict resolution, branch protection, CI checks, and Semantic Versioning (SemVer) releases—built around a modular **Notes CLI** application.

---

## Repository Structure

```text
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md   # Standardized PR description & review checklist
│   └── workflows/
│       └── ci.yml                 # GitHub Actions CI: conflict-marker check, compileall, unittest
├── docs/
│   └── merge-conflict-resolution.md  # Step-by-step post-mortem of PR #4 conflict resolution
├── src/
│   └── notes_app/
│       ├── __init__.py            # Public package exports (Note, NoteStorage, StorageError)
│       ├── models.py              # Note dataclass, tag normalization, ISO-8601 UTC timestamps
│       ├── storage.py             # JSON persistence, search, tag filtering, delete, and stats
│       └── cli.py                 # argparse CLI entry point
├── tests/
│   └── test_notes.py              # 17 unit tests covering models, storage, edge cases, and CLI
├── .gitignore
├── CHANGELOG.md
├── LICENSE
└── README.md
```

---

## Notes CLI Quickstart

Requires **Python 3.12+** (standard library only; zero external dependencies).

```bash
# Run CLI commands using PYTHONPATH=src
PYTHONPATH=src python3 -m notes_app.cli --db /tmp/notes.json add "Plan v1.0.0" --body "Publish handbook and changelog" --tags "git,release"
PYTHONPATH=src python3 -m notes_app.cli --db /tmp/notes.json list
PYTHONPATH=src python3 -m notes_app.cli --db /tmp/notes.json list --tag release
PYTHONPATH=src python3 -m notes_app.cli --db /tmp/notes.json show 1
PYTHONPATH=src python3 -m notes_app.cli --db /tmp/notes.json search "handbook" --tag git
PYTHONPATH=src python3 -m notes_app.cli --db /tmp/notes.json stats
PYTHONPATH=src python3 -m notes_app.cli --db /tmp/notes.json delete 1
```

You can also configure the storage path via the `NOTES_DB_PATH` environment variable (defaults to `~/.notes_app/notes.json`).

### Running the Test Suite

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

---

## Team Git Collaboration Handbook

### 1. Branching Model & Naming Conventions

- **`main`**: Always deployable, protected branch. Direct pushes, force pushes, and branch deletion are disabled.
- **Short-lived topic branches** created from `main`:
  - `feature/<topic>` — New capabilities (e.g., `feature/notes-core`, `feature/search-and-tags`, `feature/delete-and-stats`)
  - `fix/<topic>` — Bug fixes and edge-case patches (e.g., `fix/storage-edge-cases`)
  - `docs/<topic>` — Documentation and release-notes updates (e.g., `docs/collaboration-handbook`)
- **Branch Cleanup**: Delete both remote and local topic branches immediately after PR merge (`gh pr merge <num> --merge --delete-branch`).

### 2. Conventional Commits & SemVer Mapping

All commits follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```text
<type>(<scope>): <imperative summary>
```

| Commit Type | Purpose | SemVer Impact |
| :--- | :--- | :--- |
| `feat` | New user-facing feature | **MINOR** (`0.x.0`) |
| `fix` | Bug fix or merge-conflict resolution | **PATCH** (`0.0.x`) |
| `docs` | Documentation or changelog updates | Release-dependent |
| `test` | Adding or updating unit tests | None |
| `chore` | Repo setup, CI, templates, tooling | None |
| `BREAKING CHANGE` / `!` | Incompatible API or CLI change | **MAJOR** (`x.0.0`) |

### 3. Pull Request & Peer Review Workflow

1. Create a topic branch from `main` and commit atomic, Conventional-Commit-compliant changes.
2. Push the branch and open a Pull Request targeting `main` using [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md).
3. Wait for the **CI / `test`** workflow ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) to pass:
   - Verifies zero unresolved conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) in `src/` and `tests/`
   - Runs `python -m compileall -q src tests`
   - Runs `PYTHONPATH=src python -m unittest discover -s tests -v`
4. Conduct code review with inline diff comments:
   - Reviewers leave actionable line-level comments (e.g., PR #1 caught missing blank-title validation, resolved in commit `39e26f8`).
   - Authors reply citing the fix commit SHA and resolve every review thread before merging.
5. Merge using a standard merge commit (`--merge`) to preserve feature-branch history, and delete the merged branch.

### 4. Resolving Merge Conflicts Safely

When parallel branches modify overlapping lines (as simulated between PR #3 `feature/search-and-tags` and PR #4 `feature/delete-and-stats`):

1. Fetch and merge `origin/main` into your feature branch:
   ```bash
   git fetch origin main
   git merge origin/main
   ```
2. Inspect `git status` and resolve each conflicted file carefully so both sets of changes are preserved.
3. Verify zero conflict markers remain and all unit tests pass:
   ```bash
   ! grep -rnE '^(<<<<<<<|=======|>>>>>>>)( |$)' src tests
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   ```
4. Commit the resolution (`fix(merge): resolve conflict with main in cli and storage`), push, verify CI is green, and document the resolution in the PR discussion.

See [`docs/merge-conflict-resolution.md`](docs/merge-conflict-resolution.md) for the full post-mortem of PR #4.

### 5. Branch Protection Rules on `main`

The `main` branch enforces:
- **Require a pull request before merging** (`enforce_admins: true` — no direct pushes, even by admins)
- **Require status checks to pass before merging** (`strict: true`, required check: `test`)
- **Require conversation resolution before merging** (all PR review threads must be resolved)
- **Disallow force pushes** and **disallow branch deletions**

### 6. Release & SemVer Tagging Checklist

1. Ensure `main` is up to date, CI is green, and `CHANGELOG.md` is updated.
2. Create an **annotated** Git tag:
   ```bash
   git tag -a vX.Y.Z -m "Release vX.Y.Z: <summary>"
   git push origin vX.Y.Z
   ```
3. Publish a corresponding GitHub Release (`gh release create vX.Y.Z ...`).

#### Release History Summary

| Tag | PR | Summary |
| :--- | :--- | :--- |
| `v0.1.0` | PR #1 | Core Notes CLI (`add`, `list`, `show`), blank-title validation from PR review |
| `v0.1.1` | PR #2 | Auto-create missing parent dirs & handle corrupt/empty JSON (`StorageError`) |
| `v0.2.0` | PR #3 & PR #4 | Keyword search, tag filtering, note deletion, stats & conflict resolution |
| `v1.0.0` | PR #5 | Git Collaboration Handbook, conflict post-mortem, and `CHANGELOG.md` |
