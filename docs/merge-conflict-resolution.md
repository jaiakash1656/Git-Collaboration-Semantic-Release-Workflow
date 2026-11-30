# Merge Conflict Simulation & Resolution Post-Mortem

This document records the realistic parallel-branch merge conflict encountered and resolved during **PR #4** (`feature/delete-and-stats` → `main`), leading up to release **`v0.2.0`**.

---

## 1. Branch Topology & Root Cause

Both feature branches were created from the same base commit on `main` (**`v0.1.1`**, `1be6d75`):

```text
*   525fadd (tag: v0.2.0) Merge pull request #4 from jaiakash1656/feature/delete-and-stats
|\
| *   c0444e3 fix(merge): resolve conflict with main in cli and storage
| |\
| |/
|/|
* |   bb17ff2 Merge pull request #3 from jaiakash1656/feature/search-and-tags
|\ \
| * | a3fd4ce test(search): add unit tests for keyword search and tag filtering
| * | f8a91c2 feat(cli): expose search and tag filter options
| * | 23abddc feat(storage): implement note search and tag filtering
|/ /
| * 72cddfb test(delete): add unit tests for delete and stats commands
| * 9a0a318 feat(cli): add delete and stats subcommands
| * c47c2e3 feat(storage): add note deletion and summary statistics
|/
*   1be6d75 (tag: v0.1.1) Merge pull request #2 from jaiakash1656/fix/storage-edge-cases
```

1. **PR #3 (`feature/search-and-tags`)** merged into `main` first (`bb17ff2`), adding:
   - `search_notes()` and `list_tags()` immediately after `NoteStorage.get_note()` in `src/notes_app/storage.py`
   - `search` subparser and `if args.command == "search":` dispatch block immediately after `show` in `src/notes_app/cli.py`
2. **PR #4 (`feature/delete-and-stats`)** was still based on `1be6d75` (`v0.1.1`) and added:
   - `delete_note()` and `get_stats()` immediately after `NoteStorage.get_note()` in `src/notes_app/storage.py`
   - `delete` and `stats` subparsers and dispatch blocks immediately after `show` in `src/notes_app/cli.py`

Because both branches modified the **same adjacent line ranges** in `src/notes_app/storage.py` and `src/notes_app/cli.py`, GitHub marked PR #4 as `CONFLICTING` (`mergeStateStatus: DIRTY`).

---

## 2. Reproducing & Observing the Conflict

On `feature/delete-and-stats` (`72cddfb`), fetching and merging `origin/main` (`bb17ff2`) produced:

```text
$ git fetch origin main
$ git merge origin/main
Auto-merging src/notes_app/cli.py
CONFLICT (content): Merge conflict in src/notes_app/cli.py
Auto-merging src/notes_app/storage.py
CONFLICT (content): Merge conflict in src/notes_app/storage.py
Auto-merging tests/test_notes.py
Automatic merge failed; fix conflicts and then commit the result.
```

`tests/test_notes.py` auto-merged cleanly because PR #3 added tests to `NoteStorageTests` and `NoteCliTests`, whereas PR #4 added `DeleteAndStatsTests` at the end of the file.

### Conflict in `src/notes_app/storage.py`

```python
<<<<<<< HEAD
    def delete_note(self, note_id: int) -> bool:
        ...
    def get_stats(self) -> dict[str, Any]:
        ...
=======
    def search_notes(self, query: str = "", tag: str | None = None) -> list[Note]:
        ...
    def list_tags(self) -> list[str]:
        ...
>>>>>>> origin/main
```

### Conflict in `src/notes_app/cli.py`

1. In `build_parser()`:
   ```python
   <<<<<<< HEAD
       delete_parser = subparsers.add_parser("delete", help="Delete a note by ID.")
       ...
       subparsers.add_parser("stats", help="Display summary statistics for saved notes.")
   =======
       search_parser = subparsers.add_parser("search", help="Search notes by keyword and optional tag.")
       ...
   >>>>>>> origin/main
   ```
2. In `main()`:
   ```python
   <<<<<<< HEAD
           if args.command == "delete":
               ...
           if args.command == "stats":
               ...
   =======
           if args.command == "search":
               ...
   >>>>>>> origin/main
               return 0
   ```

---

## 3. Resolution Steps

1. **Preserved both feature sets** in `src/notes_app/storage.py` (`search_notes`, `list_tags`, `delete_note`, `get_stats`) and `src/notes_app/cli.py` (`search`, `delete`, and `stats` subparsers and handlers, ensuring `stats` retains its own `return 0`).
2. **Checked for leftover conflict markers**:
   ```bash
   ! grep -rnE '^(<<<<<<<|=======|>>>>>>>)( |$)' src tests
   ```
3. **Verified compilation and unit tests**:
   ```bash
   python3 -m compileall -q src tests
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   # Ran 17 tests in 0.022s — OK
   ```
4. **Committed and pushed the merge resolution**:
   ```bash
   git add src/notes_app/cli.py src/notes_app/storage.py
   git commit -m "fix(merge): resolve conflict with main in cli and storage"
   # Commit c0444e3
   git push origin feature/delete-and-stats
   ```
5. **Documented & merged PR #4**:
   - Posted the resolution summary in PR #4 comments.
   - Verified CI (`test`) passed and `mergeStateStatus` updated to `CLEAN` / `MERGEABLE`.
   - Merged PR #4 (`525fadd`), deleted `feature/delete-and-stats`, and tagged `v0.2.0`.
