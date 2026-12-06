"""Tests for skills/docsmith/scripts/check.py.

Each test pins one failure the checker exists to catch, plus the clean cases
that must pass. Run: python -m unittest discover tests
"""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check", ROOT / "skills" / "docsmith" / "scripts" / "check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def levels(text, is_html=False, slides=False, plan=False):
    return {name: level for level, name, _, _ in check.evaluate(text, is_html, slides, plan)}


def failed(text, **kw):
    return {name for name, level in levels(text, **kw).items() if level == "FAIL"}


def find(names, word):
    return any(word in n for n in names)


GOOD = """# Repeat notifications are skipped

The system now stores each event ID and skips an ID it has seen. The customer gets one receipt.

## How the check works

1. Add the event ID to the table.
2. If the ID is new, mark the order paid.
3. If the ID exists, log it and reply 200.

## What the tests prove

```
tests/test_webhook.py::test_duplicate_event_ignored PASSED
3 passed in 0.41s
```

Two copies arriving at the same moment are not verified.
"""


class CleanArtifacts(unittest.TestCase):
    def test_good_markdown_has_no_failures(self):
        self.assertEqual(failed(GOOD), set())

    def test_example_after_files_pass(self):
        for path in (ROOT / "examples").glob("*/after.md"):
            with self.subTest(path=path.name):
                self.assertEqual(failed(path.read_text(encoding="utf-8")), set())

    def test_skill_file_passes(self):
        self.assertEqual(failed((ROOT / "skills" / "docsmith" / "SKILL.md").read_text(encoding="utf-8")), set())


class Regressions(unittest.TestCase):
    def test_bold_label_on_every_bullet(self):
        text = "# T\n\n- **Status:** built\n- **Tests:** pass\n- **Owner:** none\n"
        self.assertTrue(find(failed(text), "bold-label"))

    def test_horizontal_rules_between_sections(self):
        text = "# A\n\nOne.\n\n---\n\n## B\n\nTwo.\n\n---\n\n## C\n\nThree.\n"
        self.assertTrue(find(failed(text), "horizontal rules"))

    def test_slide_separators_are_allowed(self):
        text = "".join(f"## Slide {i}: Point {i}\n\nText.\n\n---\n\n" for i in range(1, 5))
        self.assertFalse(find(failed(text), "horizontal rules"))

    def test_dash_connectors(self):
        self.assertTrue(find(failed("# T\n\nThe policy — announced late — applies.\n"), "dash"))

    def test_number_ranges_are_not_dashes(self):
        self.assertFalse(find(failed("# T\n\nPages 10–12 cover it.\n"), "dash"))

    def test_sentence_length_heading(self):
        text = "# Fix the prompt first, and automate only the failures that survive a clear prompt\n\nText.\n"
        self.assertTrue(find(failed(text), "headings"))

    def test_run_up_and_self_reference(self):
        self.assertTrue(find(failed("# T\n\nHere's what you need to know. This section explains it.\n"), "run-ups"))

    def test_tables_of_prose(self):
        row = "| A | " + "word " * 20 + "|\n"
        text = "# T\n\n| Item | Detail |\n|---|---|\n" + row * 4
        self.assertTrue(find(failed(text), "table cells"))

    def test_slide_style_reading_page(self):
        html = "<style>.big{font-size:84px}.hero{min-height:100svh}</style><h1>Guide</h1><p>Text.</p>"
        self.assertTrue(find(failed(html, is_html=True), "reading layout"))

    def test_works_claim_without_proof_warns(self):
        found = levels("# T\n\nAll 3 tests pass and it works as expected.\n")
        self.assertEqual(found["a works-claim has pasted proof or says 'not verified'"], "WARN")

    def test_plan_without_not_doing_fails(self):
        text = "# Plan\n\n## Smallest version\n\n1. Accept a folder. Verify: run on examples/.\n"
        self.assertIn("plan has a 'Not doing' section", failed(text, plan=True))

    def test_plan_steps_without_verify_fail(self):
        text = ("# Plan\n\n## Smallest version\n\n1. Add folder support.\n2. Update the README.\n"
                "\n## Not doing\n\n- Parallel runs, because folders are small.\n")
        self.assertIn("each step says how to verify it", failed(text, plan=True))

    def test_plan_speculative_machinery_warns_only_before_later(self):
        text = ("# Plan\n\n## Smallest version\n\n1. Add a plugin registry. Verify: tests pass.\n"
                "\n## Not doing\n\n- A reporter framework, because nobody asked.\n")
        hits = {name: (lv, h) for lv, name, h, _ in check.evaluate(text, plan=True)}
        level, found = hits["no speculative machinery before 'Later'"]
        self.assertEqual(level, "WARN")
        self.assertTrue(all("framework" not in f for f in found))

    def test_lean_plan_passes(self):
        text = ("# Check a whole folder\n\n## Smallest version\n\n"
                "1. Accept a folder path in check.py. Verify: running it on examples/ prints one result per file.\n"
                "\n## Not doing\n\n- A config file, because one flag is enough.\n")
        self.assertEqual(failed(text, plan=True), set())

    def test_example_before_file_fails(self):
        before = (ROOT / "examples" / "build-recap" / "before.md").read_text(encoding="utf-8")
        self.assertTrue(failed(before))


if __name__ == "__main__":
    unittest.main()
