# Plans

Use this when the artifact is a plan, spec or proposal to change an existing codebase or product. The user brings a vision. The plan's job is to deliver that vision with the smallest change that fits the existing code, not to design the best possible system.

Adapted from the Karpathy-inspired coding guidelines: think before building, simplicity first, surgical changes, goal-driven steps.

## Before you plan

1. Restate the goal in one sentence, in the user's words. Keep their nouns and verbs.
2. Read the code that the goal touches. Find what already exists: the function, file, pattern or command you can extend.
3. List your assumptions. If an assumption would change the plan, or the request has two readings, ask before planning. Do not pick a reading silently.
4. If a simpler approach than the user's suggestion exists, say so first.

## The plan has these parts, in this order

1. Goal: the user's sentence, plus one check that proves it is done.
2. What exists: the files, functions and patterns the plan reuses, with paths.
3. Smallest version: numbered steps that deliver the goal and nothing more. Each step names the files it touches and how to verify it, such as `1. Accept a folder path in check.py → verify: running it on examples/ prints one result per file.` Aim for five steps or fewer.
4. Later, only if needed: increments that would extend the smallest version. Each names the signal that would justify it ("if users ask for CI output").
5. Not doing: ideas you considered and cut, each with a short reason.
6. Decisions: each written as "chose X over Y because Z". Include the simpler option you rejected, and why it was not enough.
7. Open questions: only questions whose answer would change a step.

Run `python scripts/check.py <plan> --plan` to check for the "Not doing" section, a verify check on each step, and speculative machinery before "Later".

## Trace every step to the request

Each item in "Smallest version" must trace to words in the user's request or to a step it cannot work without. Anything else moves to "Later" or "Not doing". This includes good ideas.

## Spend complexity only when forced

The smallest version adds none of these unless a step cannot work without it. When it does, the Decisions part names the requirement that forces it.

- A new dependency, framework, service or file format
- A new abstraction, base class, plugin point or registry
- A configuration option, flag or setting the user did not ask for
- A new module or folder when an existing one can hold the change
- Error handling for cases that cannot happen
- Rewrites, renames or reorganizations of code the goal does not touch

Prefer extending the existing function to adding a new one. Keep a helper used once inline. Match the codebase's current style, even where you would write it differently.

## Keep changes surgical

List the exact files each step touches. Do not plan cleanups of nearby code. If you notice unrelated problems, list them under "Noticed, not touching" at the end, without fixing them.

## Size check before you deliver

- Would a senior engineer who knows this codebase call the plan overbuilt?
- Does the smallest version add more new files or concepts than it changes existing ones? If so, shrink it.
- Could step 1 alone ship and be useful? If not, reorder so it can.
