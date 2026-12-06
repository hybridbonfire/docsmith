# Plan: check a whole folder in one run

After this change, `python check.py docs/` checks every Markdown and HTML file under `docs/` and exits 1 if any file fails. Running it on one file prints exactly what it prints today. The work touches four files and fits in about half a day. Decision wanted from the maintainer before work starts: approve the scope and the three open questions at the end.

## Today a folder crashes the checker

`check.py` reads one path from `sys.argv[1]` and opens it as a file (`run()`, line 214). Given a folder, it crashes before it checks anything:

```
$ python skills/docsmith/scripts/check.py examples
  File ".../check.py", line 214, in run
    text = open(path, encoding="utf-8").read()
PermissionError: [Errno 13] Permission denied: 'examples'
```

That run was on Windows. On Linux the same line raises `IsADirectoryError` (inference, not verified). So people check files one by one, or write a shell loop like the one in `.github/workflows/ci.yml`. A loop needs shell globbing, and PowerShell does not expand `*.md` for a Python script, so Windows users have no easy route.

The same parsing has a second bug. `check.py --slides README.md` treats `--slides` as the path and crashes with `FileNotFoundError: '--slides'`. The plan fixes this because the new argument handling replaces that code anyway.

## What users will be able to run

| Command | Result |
|---|---|
| `check.py report.md` | Same output and exit code as today |
| `check.py docs/` | Checks every `.md`, `.html`, `.htm` under `docs/`, recursively |
| `check.py a.md b.md docs/` | Checks the files and folders given, in that order |
| `check.py --slides decks/` | Applies `--slides` to every file found |
| `check.py empty-folder/` | Prints "no Markdown or HTML files found", exits 2 |

Exit codes: 0 when no file has a FAIL, 1 when at least one file has a FAIL or cannot be read, 2 for a usage error or no files found. A folder with nothing to check exits 2, so a CI job pointed at the wrong path fails loudly instead of passing.

In a multi-file run, each file gets a header line, its findings, and its usual summary line. A total line comes last. Invented example of the format:

```
== examples/build-recap/before.md
FAIL  no bold-label bullets. A bold label on every item is decoration. Write the item as a sentence.
      line 7
      line 8
      line 9
11 passed, 1 warnings, 2 failures

== examples/build-recap/after.md
14 passed, 0 warnings, 0 failures

2 files: 1 with failures, 0 with warnings only, 1 clean
```

## Scope in and out

In scope:

- Accept any number of file and folder paths, and flags in any position.
- Walk folders recursively, sorted for stable output, keeping `.md`, `.html` and `.htm`.
- Skip folders whose name starts with `.` (such as `.git`) and `node_modules`.
- Report an unreadable or non-UTF-8 file as a failure and keep checking the rest.
- Tests, README, docstring and CI updates.

Out of scope for this change: an `--exclude` pattern, parallel checking, JSON output, and a quiet mode that hides clean files. Each is easy to add later on top of the same file list.

A file named directly is always checked, whatever its extension. This keeps today's behavior for files such as `adapters/cursor/docsmith.mdc`, which the checker reads as Markdown. The extension filter applies only inside folders.

## Steps, each with its expected result

All code changes go in `skills/docsmith/scripts/check.py`. It stays stdlib only and runs on Python 3.8.

1. Add `collect(paths)`. It returns a file as given, and walks a folder with `os.walk`, pruning hidden folders and `node_modules`. Expected: `collect(["examples"])` returns the 5 Markdown files under `examples/`, sorted.
2. Split `run()` into `check_one(path, slides)`. It prints findings and the summary line as today, and returns the FAIL count. It catches `OSError` and `UnicodeDecodeError`, prints `ERROR  could not read: <reason>`, and counts that as a failure. Expected: output for one file is byte-identical to today.
3. Add `main(argv)`. It splits flags from paths, calls `collect`, and handles the no-files case with exit 2. One path that is a file runs `check_one` with no header. Anything else prints a header per file and the total line. Expected: `check.py --slides README.md` runs instead of crashing.
4. Change the entry point to `sys.exit(main(sys.argv[1:]))` and keep the stdout `reconfigure` call. Update the module docstring to `Usage: python check.py <file or folder>... [--slides]`. Expected: running with no arguments still prints the docstring and exits 2.
5. Add tests to `tests/test_check.py` (listed in the next section). Expected: `python -m unittest discover tests` passes, 14 existing tests plus the new ones.
6. Update the README section "The checker" with a folder example and the exit codes. Expected: `check.py README.md` still reports 0 failures.
7. Replace the CI loop with one call: `check.py skills/docsmith/SKILL.md README.md examples/*/after.md`. Expected: CI passes and runs the checker once.

`skills/docsmith/SKILL.md` stays unchanged. An agent following the skill checks the one artifact it wrote, so `<file>` is still right. Changing that line would also break `CHECK_LINE` in `tools/build_adapters.py`, which matches the exact text `Run \`python scripts/check.py <file>\``. If the regex stops matching, the adapters silently keep the skill's line with the wrong script path.

## Tests that pin the new behavior

Each test builds its files in a `tempfile.TemporaryDirectory` and calls `check.main([...])` with stdout captured by `contextlib.redirect_stdout`.

- A folder with `a.md`, `b.html`, `notes.txt`, `sub/c.md` and `.hidden/d.md` collects `a.md`, `b.html`, `sub/c.md` in that order.
- A folder holding only the existing `GOOD` text exits 0. Adding a file with three bold-label bullets makes it exit 1.
- An empty folder exits 2.
- A single-file run prints no `==` header, and its last line matches `\d+ passed, \d+ warnings, \d+ failures`.
- `--slides` placed before the path is read as a flag.
- A file of invalid UTF-8 bytes counts as a failure, and the next file is still checked.

## The repo itself would not pass a folder run

I ran today's checker on every Markdown file in the repo, one at a time. Two files fail, and both are deliberate bad inputs kept as examples:

```
examples/build-recap/before.md        11 passed, 1 warnings, 2 failures
examples/decision-memo/input-notes.md 13 passed, 0 warnings, 1 failures
```

Every other file has 0 failures. The adapters and `SKILL.md` each have 1 warning. The test suite passes today (`Ran 14 tests ... OK`).

So `check.py examples/` or `check.py .` will exit 1 on this repo, which is correct behavior. It is also why step 7 lists paths for CI instead of pointing at `examples/`.

## Risks and how the plan handles them

Recursion can reach large trees such as `node_modules`, which hold many package READMEs. The walk prunes that folder and hidden folders. A user who needs another exclusion can pass narrower paths until `--exclude` exists.

`--slides` applies to every file in the run. A mixed folder of decks and reading pages would check the reading pages with slide limits. The per-file autodetect (three or more "Slide N" headings) still works without the flag, so the README will advise leaving the flag off for mixed folders.

Changing a missing single file from a traceback to an `ERROR` line changes the output, but the exit code stays 1. No test or CI step depends on the traceback text.

## Open questions for the maintainer

1. Should folders recurse by default? The plan says yes, because docs folders usually nest. A `--no-recurse` flag is the alternative.
2. Should `.mdc` and `.markdown` count inside folders? The plan leaves them out, because the only `.mdc` file is a generated adapter.
3. Should a folder run hide clean files and print only the total? The plan prints every file, because the per-file line confirms which files were checked.
