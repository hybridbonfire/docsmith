# docsmith

docsmith is an agent skill that makes AI-written documents easy to read and act on. It works with Claude, Codex, Gemini, Cursor, Copilot, ChatGPT and any model that takes a system prompt.

Give it a request such as "explain what you built" or "write the decision memo". It returns an artifact that opens with the point, follows the reader's goal, explains the mechanism, and shows its evidence. A bundled checker catches the habits that make AI text hard to read.

## What changes

The same build notes, written up once without docsmith and once with it. Both files are in [examples/build-recap](examples/build-recap).

| | Before | After |
|---|---|---|
| Opening | A status table with a bold label on each row | The point, the status, and the decision wanted, in three sentences |
| Diagram | A flowchart | A sequence diagram, because several parts call each other |
| Proof | A sentence saying the tests pass | The real test output, pasted, plus what is not verified |
| Checker | 2 failures | Clean |
| Length | 1,098 words | 921 words |

A second example, a vendor decision memo, is in [examples/decision-memo](examples/decision-memo).

## Plans that stay small

Agents asked to plan a feature tend to design a bigger system than you asked for. docsmith plans deliver your request with the smallest change that fits the existing code. The rules adapt the [Karpathy-inspired coding guidelines](https://github.com/forrestchang/andrej-karpathy-skills) to planning:

1. Restate the goal in your words, read the code it touches, and ask before guessing.
2. Build a smallest version: about five steps, each with the files it touches and a verify check.
3. Trace each step to your request. Good ideas that do not trace go under "Later" or "Not doing", each with a reason.
4. Add no new dependency, abstraction, option or module unless a step cannot work without it, and say which step.
5. Keep changes surgical. Problems noticed nearby are listed, not fixed.

Same request, same repo, in [examples/feature-plan](examples/feature-plan):

| | Before | After |
|---|---|---|
| Build steps | 7, plus a test list and CI changes | 3 |
| New functions | 3 (`collect`, `check_one`, `main`) | 0, extends the existing `run()` |
| Extras | Exit-code policy, error handling, folder pruning, an unrelated bug fix | Parked under "Later" and "Not doing" |
| Plan check | Fails: no "Not doing" section | Clean |

## Install it for your tool

The skill folder is [skills/docsmith](skills/docsmith). Tools that read skills use it directly. For other tools, use the matching single-file adapter in [adapters](adapters).

| Tool | Do this |
|---|---|
| Claude Code | Copy `skills/docsmith` to `~/.claude/skills/`, then run `/docsmith` |
| Claude apps | Zip the `skills/docsmith` folder and upload it as a custom skill. |
| Codex CLI | Copy `skills/docsmith` to `~/.codex/skills/` or `~/.agents/skills/`. |
| Gemini CLI | Copy `skills/docsmith` to `~/.agents/skills/`, or copy `adapters/GEMINI.md` into your project. |
| Cursor | Copy `adapters/cursor/docsmith.mdc` to `.cursor/rules/` in your project. |
| GitHub Copilot | Copy `adapters/copilot-instructions.md` to `.github/copilot-instructions.md`. |
| Other coding agents | Add `adapters/AGENTS.md` to your project's `AGENTS.md`. |
| ChatGPT, Gemini, any API | Paste `adapters/system-prompt.md` into custom instructions, a custom GPT or Gem, or the system prompt. |

To use the checker with an adapter, copy `skills/docsmith/scripts/check.py` into a `docsmith/scripts/` folder in your project. The adapters fall back to a manual check when the script is missing.

```sh
git clone https://github.com/hybridbonfire/docsmith
cp -r docsmith/skills/docsmith ~/.claude/skills/
```

## How it works

The skill runs five steps in order. Artifacts under one screen skip steps 3 and 4.

1. Name the goal. The agent finishes the sentence "After reading this, the reader can ___" with something testable.
2. Structure by goal. A table maps the reader's goal to an opening and a framework. A decision gets the Pyramid Principle, a proposal Working Backwards and Shape Up, and an explanation first principles. A skill to learn gets a worked example, and a lookup gets a uniform reference.
3. Write. Headings of 3 to 8 words state the finding. Paragraphs stay at three sentences. Sentences follow a light pass of Simplified Technical English (ASD-STE100), and common AI patterns are removed.
4. Show evidence and pick visuals. Claims that something works carry pasted proof or the words "not verified". A table picks the diagram type from what the reader needs to see.
5. Check. The agent runs the checker, then confirms that the reader can do the step 1 task from the artifact alone.

A short "when rules collide" list settles conflicts. The user's request wins, facts beat brevity, and the point comes before any hook.

## The checker

`check.py` tests a Markdown or HTML artifact for failures found while the skill was built. It needs Python 3.8 or later and nothing else.

```sh
python skills/docsmith/scripts/check.py report.md
python skills/docsmith/scripts/check.py deck.md --slides
python skills/docsmith/scripts/check.py plan.md --plan
```

It fails on a bold label on every bullet, rules between sections, dash connectors, and sentence-length headings. It also fails on wall paragraphs, tables of prose, inflated words, openers that announce the point, and slide-style reading pages.

It warns on long sentences, too many tables, a works-claim with no proof, and heavy use of color. With `--plan`, it also fails a plan with no "Not doing" section or unverifiable steps, and warns on speculative machinery before "Later". The patterns are simple, so read each hit before you change the text.

## Layout for long reading

When the agent controls the layout of a long artifact, it uses [reading-design.md](skills/docsmith/references/reading-design.md). The default is a docs page: one text column, a contents sidebar, neutral colors with one accent, and figures inside the text. It avoids slide-style heroes and colored bands, which read badly in long documents. The type and color defaults follow Vercel's Geist design system.

## Where the rules come from

Each rule maps to research or established practice. Examples include Kintsch on comprehension, worked-example studies, Diátaxis, Minto, Zelazny and ASD-STE100. The full list with links is in [why-these-rules.md](skills/docsmith/references/why-these-rules.md).

## Contributing

Edit only `skills/docsmith`. Then rebuild the adapters and run the tests:

```sh
python tools/build_adapters.py
python -m unittest discover tests
```

CI runs the same checks on every push and fails if the adapters are out of date or a test fails. When you find a new failure in real output, add a check to `check.py` and a test that pins it.

## License

MIT. See [LICENSE](LICENSE).
