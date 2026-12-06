# Plan: check a whole folder in one run

`check.py` will accept a folder path as well as a file path. It checks every `.md` and `.html` file under that folder, prints each file's results under its name, and ends with one summary line. The change sits inside the existing `run()` function in `skills/docsmith/scripts/check.py`, plus one test and two lines of docs. Nothing else moves.

Decision wanted from you: approve the plan, and answer the one open question at the end (search subfolders or not). The plan assumes "yes, search subfolders".

## Goal: one command checks every doc

Your request: "I want people to be able to check all the docs in a folder at once with the checker, not one file at a time."

Done when this command prints a result block for each of the 3 Markdown files in the folder and exits 0:

```sh
python skills/docsmith/scripts/check.py skills/docsmith
```

## What exists today: one file per run

- `run(path, slides)` in `skills/docsmith/scripts/check.py` (line 213) reads one file, calls `evaluate()`, prints the FAIL and WARN lines, and returns 1 if any check failed.
- The `__main__` block (line 228) passes `sys.argv[1]` straight to `run()`. It already handles `--slides` and exits with `run()`'s return value.
- `evaluate()` picks the HTML or Markdown parser from the file extension (`.html`, `.htm`, else Markdown). The folder loop can reuse that same extension list.
- `tests/test_check.py` loads `check.py` as a module, so a test can call `check.run()` directly.
- CI (`.github/workflows/ci.yml`) works around the gap today with a shell loop: `for f in examples/*/after.md; do ...; done`.

Passing a folder today crashes. Run on Windows against this repo:

```
$ python skills/docsmith/scripts/check.py examples
PermissionError: [Errno 13] Permission denied: 'examples'
```

On Linux and macOS the same call raises `IsADirectoryError` (inferred from how `open()` behaves on a directory, not run).

## Smallest version: three steps

1. Make `run()` accept a folder in `skills/docsmith/scripts/check.py`. When `path` is a directory, collect `.md`, `.html` and `.htm` files under it, sorted by path. For each file, print `== <path> ==` and call `run()` on it. Then print `N files checked, M with failures: <paths>` and return 1 if any file failed. A file path behaves exactly as before. → verify: `python skills/docsmith/scripts/check.py skills/docsmith` prints 3 blocks, ends with `3 files checked, 0 with failures`, and exits 0. Running it on `examples` prints 5 blocks, names `examples/build-recap/before.md` and `examples/decision-memo/input-notes.md` as failing, and exits 1.
2. Add a folder test to `tests/test_check.py`. Write the existing `GOOD` text and one failing text into a temporary folder, one of them in a subfolder. Assert that `check.run(folder)` returns 1 and that both file names appear in the captured output. Assert that a folder holding only `GOOD` returns 0. → verify: `python -m unittest discover tests -v` passes, including the new test.
3. Document the folder form in `check.py` and `README.md`. In `check.py`, edit the docstring usage line (line 4). In `README.md`, under "The checker", add `python skills/docsmith/scripts/check.py docs/` as a third example. → verify: `python skills/docsmith/scripts/check.py README.md` still reports 0 failures, and `python tools/build_adapters.py --check` still passes.

Step 1 alone ships the feature. Steps 2 and 3 protect it and tell people it exists.

## Later, only if needed

- Skip folders such as `node_modules`, `.git` and `.venv`, if people run the checker on a project root and get hits from installed packages.
- Exit with an error when a folder holds no `.md` or `.html` files, if someone's CI passes silently on a mistyped or empty folder. The summary line already shows `0 files checked`, so the case is visible.
- Accept several paths in one call, such as `check.py a.md b.md docs/`, if people ask to mix files and folders.
- Print only failing files, if output from large folders gets too long to read.

## Not doing

- Changing the CI loop to `check.py examples`. The `examples` folder holds `before.md` and `input-notes.md`, which fail on purpose, so CI would go red. The loop over `after.md` files stays.
- Changing the check step in `SKILL.md`. The agent checks the one artifact it just wrote. Editing that line would also force an adapter rebuild through `tools/build_adapters.py`.
- A `--recursive` flag or a file-pattern option. Nobody asked for them, and the open question below settles the subfolder choice once.
- Parallel checking. Each file takes milliseconds, so a folder of docs finishes in well under a second.
- A JSON or CI-specific output format. The exit code already tells CI whether anything failed.

## Decisions

- Chose to extend `run()` over adding a new `run_folder()` function, because `run()` already owns reading, printing and the return code. A directory branch at its top reuses all of that. The test can still call it directly.
- Chose folder support in the checker over documenting a shell loop, which is the simpler option and already works in CI. The loop was not enough because it differs between bash and PowerShell, does not reach subfolders without extra syntax, and needs exit codes collected by hand. Your request also names the checker as the place this should live.
- Chose to search subfolders over checking only the top level, because this repo keeps its own docs in subfolders. A top-level-only search of `examples/` finds 0 files. We give up predictability on large trees, which the `node_modules` item under "Later" would fix.
- Chose a one-line summary at the end over no summary. With 5 or more files, the per-file blocks scroll past, and the summary names the failing files in one place. It also makes an empty folder visible without any extra error handling.
- Chose to reuse the extensions `evaluate()` already understands (`.md`, `.html`, `.htm`). Other text files would be parsed as Markdown and produce noise.

## Open question

- Should the checker search subfolders, or only the folder you name? The plan assumes subfolders. If you want top level only, step 1 swaps `rglob` for `glob`, and the step 1 check on `examples` would find 0 files instead of 5.

## Noticed, not touching

- The `__main__` block reads the path from `sys.argv[1]`. Running `check.py --slides deck.md` therefore treats `--slides` as the path and crashes. The folder change keeps this behavior.
