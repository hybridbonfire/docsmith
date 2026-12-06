---
name: docsmith
description: Creates or polishes text artifacts so readers can follow the reasoning, find what matters, and act on it. Use for guides, explainers, reports, research, handoffs, specs, build recaps, READMEs, slides, or pages, and when asked to make existing material clearer, more engaging, scannable, or ADHD-friendly. Routine chat replies, code comments, and commit messages are outside its scope.
---

# Docsmith

The reader is smart, lacks project context, and loses the thread quickly. Do the steps in order. For an artifact under one screen, do steps 1, 2 and 5.

## 1. Name the goal

Complete: "After reading this, the reader can ___." Make it testable, such as "predict what happens when the same payment notification arrives twice, and find the test that proves it". Cut whatever does not serve it, or move it to the end.

## 2. Structure by goal

| Reader needs to | Open with | Build with |
|---|---|---|
| Decide | Recommendation and decision wanted | Pyramid Principle: reasons with evidence, best alternative, what would change the call |
| Approve a proposal | The user outcome | Working Backwards and Shape Up: success measure, scope in and out, time budget |
| Approve a plan to change code | The goal in the user's words | The smallest change that fits the existing code: read [Plans](references/plans.md) first |
| Do a task | What "done" looks like | Numbered steps, each with its expected result |
| Understand why | The idea in two plain sentences | First principles: known facts, named assumptions, each cause in order, what changes if a condition changes |
| Learn a skill | The skill and why it matters | Worked example: one real case start to end, then a changed case to predict |
| Look something up | Scope and how to find an entry | Uniform entries, predictable labels |

Two goals mean two parts, main goal first. Open every artifact with the point: the takeaway, why it matters to this reader, and any action wanted, with owner and date. Put reference material last.

## 3. Write

- Keep to these limits: heading 3 to 8 words, paragraph 3 sentences, list about 5 items, instruction one action and 20 words, other sentences about 25 words, table 5 columns with cells of about 12 words.
- State the finding in each heading. In reference material, name the entry.
- Apply ASD-STE100 lightly: active voice, named actor, common words, one name per thing.
- Explain the mechanism: "The handler stores each event ID and skips one it has seen", not "We use idempotency". Define each term at first use, and write the "because" between ideas.
- Use real cases and numbers from the source. After the takeaway, a true story or surprising number earns attention. A teaching piece carries one example throughout.
- Give steps a numbered list, causes and trade-offs prose, and same-field comparisons a table.
- State a choice as "chose X over Y because Z, gave up W". Put a caveat beside its claim. Label inferences and invented examples.
- In a rewrite, keep every fact, number, caveat and citation. Shorten by moving detail to the end.
- Remove AI patterns: "not X but Y", restating closers, announcing openers, forced threes, dash connectors, inflated words, sentences about the document, a bold label on every bullet. Run `humanizer` in embedded mode if available.

## 4. Evidence and visuals

Paste proof beside any claim that something works: real test output in a code block, a screenshot, data, or a dated source. Without proof, write "not verified".

Use a visual only when the content has a shape. Write its one claim, then pick the form:

| Reader needs to see | Use |
|---|---|
| Who calls whom, in order | Sequence diagram, also when it branches |
| Branches or loops inside one actor | Flowchart |
| States and transitions | State diagram |
| Quantities compared | Chart titled with its message |
| The effect of changing an input | Interactive control |
| Behavior over time | Recording or run output |

Place it beside its text, label each arrow with a verb, and state its takeaway in one sentence.

For the layout of a long reading artifact you control, read [Reading design](references/reading-design.md).

## 5. Check

Run `python scripts/check.py <file>` on Markdown or HTML (`--slides` for a deck, `--plan` for a plan). Fix every FAIL and review every WARN. Then confirm:

- [ ] The opening alone gives the point and the action wanted.
- [ ] The headings in order tell the story.
- [ ] The step 1 task works from the artifact alone. For a teaching piece, try a case it does not show.
- [ ] Each visual has the form the table assigns.
- [ ] Every number, caveat and story matches the source.
- [ ] A renderable artifact was viewed once: the opening and one dense section, wide and narrow.

## When rules collide

1. The user's request and the medium's conventions beat this skill.
2. Facts beat brevity. Keep any detail that could change the reader's action.
3. The point comes before the hook.
4. Precision beats limits. Keep the exact term and the "because".
5. Color and emphasis only carry meaning.
6. In a plan, the user's request beats a better design. Extras go under "Later" or "Not doing".

Sources, for changing this skill: [Rationale](references/why-these-rules.md).
