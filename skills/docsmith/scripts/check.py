"""Property checks for a docsmith artifact (.md or .html).

Each check is one failure that was found and fixed while this skill was built.
Usage: python check.py <file> [--slides] [--plan]
Exit code 1 if any FAIL. WARN lines need a look, not always a fix.
Stdlib only.
"""
import html
import re
import sys

INFLATED = ("crucial pivotal seamless seamlessly leverage leverages leveraging delve delves "
            "showcase showcases testament underscore underscores tapestry meticulous "
            "meticulously vibrant").split()
RUN_UPS = ("here's what you need to know", "let's dive", "let's explore", "let's break this down",
           "without further ado", "it is important to note", "it's important to note")
SELF_TALK = (r"\bthis (section|document|guide|page) (explains|covers|describes|outlines|walks)",
             r"\bthe (table|diagram|figure|chart|section) below (shows|compares|lists|explains)")
CONTRAST = (r"\b(it'?s|this is|that is|they are) not (just|only|merely|simply)\b",
            r"\bnot (just|only|merely) [^.;:\n]{1,60}?[,;] (but|it'?s)\b",
            r"\bisn'?t (just|only|merely) (a|an|the|about)\b")


def words(s):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'%$.\-]*", s)


def sentences(s):
    s = re.sub(r"\b(e\.g|i\.e|vs|etc|Fig|approx)\.", lambda m: m.group(0)[:-1], s)
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", s) if x.strip()]


def md_inline(s):
    s = re.sub(r"`[^`]*`", " code ", s)
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return re.sub(r"[*_]{1,3}", "", s)


def parse_md(text):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    doc = dict(headings=[], paras=[], items=[], steps=[], tables=[], hr=0, bold_items=[], fences=[])
    lines, i, buf, start = text.split("\n"), 0, [], 0

    def flush():
        if buf:
            doc["paras"].append((start, md_inline(" ".join(buf))))
            buf.clear()

    while i < len(lines):
        ln, n = lines[i], i + 1
        fence = re.match(r"\s*(```|~~~)\s*(\w*)", ln)
        if fence:
            flush()
            j = i + 1
            while j < len(lines) and not re.match(r"\s*(```|~~~)\s*$", lines[j]):
                j += 1
            doc["fences"].append((n, fence.group(2).lower(), "\n".join(lines[i + 1:j])))
            i = j + 1
            continue
        if re.match(r"\s*([-*_])(\s*\1){2,}\s*$", ln):
            flush()
            doc["hr"] += 1
        elif re.match(r"#{1,6}\s", ln):
            flush()
            doc["headings"].append((n, md_inline(re.sub(r"^#+\s*", "", ln)).strip()))
        elif ln.lstrip().startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                if not re.match(r"\s*\|[\s:|-]+\|?\s*$", lines[i]):
                    rows.append([md_inline(c).strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            doc["tables"].append((n, rows))
            continue
        else:
            item = re.match(r"\s*(?:>\s*)*([-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.*)", ln)
            if item:
                flush()
                body = item.group(2)
                if re.match(r"\*\*[^*]{1,40}?[:.]?\*\*\s*[:.]?\s*\S", body):
                    doc["bold_items"].append(n)
                kind = "steps" if item.group(1)[0].isdigit() else "items"
                doc[kind].append((n, md_inline(body)))
            elif ln.strip() == "":
                flush()
            else:
                if not buf:
                    start = n
                buf.append(re.sub(r"^\s*(>\s*)+", "", ln))
        i += 1
    flush()
    return doc


def parse_html(text):
    doc = dict(headings=[], paras=[], items=[], steps=[], tables=[], hr=0, bold_items=[], fences=[])
    css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", text, flags=re.S | re.I))
    body = re.sub(r"<(style|script|title)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)

    def line_of(pos):
        return text.count("\n", 0, text.find(body[pos:pos + 40])) + 1 if body[pos:pos + 40] in text else 0

    def clean(s):
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

    doc["hr"] = len(re.findall(r"<hr\b", body, flags=re.I))
    for m in re.finditer(r"<h[1-6][^>]*>(.*?)</h[1-6]>", body, flags=re.S | re.I):
        doc["headings"].append((line_of(m.start()), clean(m.group(1))))
    for m in re.finditer(r"<p\b[^>]*>(.*?)</p>", body, flags=re.S | re.I):
        doc["paras"].append((line_of(m.start()), clean(m.group(1))))
    for lst in re.finditer(r"<(ol|ul)\b[^>]*>(.*?)</\1>", body, flags=re.S | re.I):
        for m in re.finditer(r"<li\b[^>]*>(.*?)</li>", lst.group(2), flags=re.S | re.I):
            n = line_of(lst.start())
            if re.match(r"\s*<(b|strong)\b[^>]*>[^<]{1,40}</\1>\s*[:.]?\s*\S", m.group(1), flags=re.I):
                doc["bold_items"].append(n)
            doc["steps" if lst.group(1).lower() == "ol" else "items"].append((n, clean(m.group(1))))
    for t in re.finditer(r"<table\b[^>]*>(.*?)</table>", body, flags=re.S | re.I):
        rows = [[clean(c) for c in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", r, flags=re.S | re.I)]
                for r in re.findall(r"<tr\b[^>]*>(.*?)</tr>", t.group(1), flags=re.S | re.I)]
        doc["tables"].append((line_of(t.start()), rows))
    for m in re.finditer(r"<pre\b[^>]*>(.*?)</pre>", body, flags=re.S | re.I):
        doc["fences"].append((line_of(m.start()), "mermaid" if "mermaid" in m.group(0)[:80] else "", clean(m.group(1))))
    doc["css"] = css
    return doc


def evaluate(text, is_html=False, slides=False, plan=False):
    """Return a list of (level, check_name, hits, why). level is PASS, WARN or FAIL."""
    doc = parse_html(text) if is_html else parse_md(text)
    slides = slides or sum(1 for _, h in doc["headings"] if re.match(r"slide\s*\d", h, re.I)) >= 3
    prose = [p for p in doc["paras"]] + doc["items"] + doc["steps"]
    all_text = " ".join(t for _, t in prose + doc["headings"])
    out = []

    def report(level, name, hits, why):
        out.append((level if hits else "PASS", name, hits, why))

    # 1. Bold label on every bullet or step (seen in every early draft).
    b = doc["bold_items"]
    report("FAIL" if len(b) >= 3 else "WARN", "no bold-label bullets", [f"line {n}" for n in b] if len(b) >= 2 else [],
           "A bold label on every item is decoration. Write the item as a sentence.")

    # 2. Horizontal rule between sections (slide separators are exempt).
    report("FAIL", "no horizontal rules between sections",
           [f"{doc['hr']} rules"] if doc["hr"] >= 2 and not slides else [], "Headings and space already separate sections.")

    # 3. Dashes used as connectors.
    d = [f"line {n}: ...{t[max(0, t.find(c) - 25):t.find(c) + 25]}..." for n, t in prose + doc["headings"]
         for c in ("—", "–", " -- ") if c in t and not re.search(r"\d\s?–\s?\d", t)]
    report("FAIL", "no dash connectors", d[:6], "Use a period, comma, colon or parentheses.")

    # 4. Sentence-length headings (the evals doc had 12 to 15 word headings).
    limit = 14 if slides else 10  # a slide title states a full claim
    heads = [(n, re.sub(r"^slide\s*\d+\s*(\([^)]*\))?\s*[:.]\s*", "", t, flags=re.I)) for n, t in doc["headings"]]
    h = [f"line {n}: {len(words(t))} words: {t}" for n, t in heads if len(words(t)) > limit]
    report("WARN" if slides else "FAIL", f"headings are {limit} words or fewer (aim for 3 to 8)", h,
           "A long heading reads as a paragraph.")

    # 5. Steps over 20 words; sentences over 30 words (ASD-STE100, with tolerance).
    s = [f"line {n}: {len(words(x))} words: {x[:70]}..." for n, t in doc["steps"]
         for x in sentences(t)[:1] if len(words(x)) > 24]
    report("WARN", "each step opens with an instruction of about 20 words or fewer", s[:6], "One action per sentence.")
    long_s = [f"line {n}: {len(words(x))} words: {x[:70]}..." for n, t in prose for x in sentences(t) if len(words(x)) > 32]
    report("FAIL" if len(long_s) > 3 else "WARN", "sentences stay near 25 words", long_s[:6], "Split the sentence or cut it.")

    # 6. Wall paragraphs.
    w = [f"line {n}: {len(sentences(t))} sentences" for n, t in doc["paras"] if len(sentences(t)) > 4]
    report("FAIL" if len(w) > 2 else "WARN", "paragraphs are 3 sentences or fewer", w[:6], "Split, or turn into a list or table.")

    # 7. Tables holding prose, or too many tables (the evals doc had 13).
    cells = [(n, c) for n, rows in doc["tables"] for r in rows[1:] for c in r]
    wordy = [f"line {n}: {len(words(c))} words: {c[:60]}..." for n, c in cells if len(words(c)) > 16]
    report("FAIL" if cells and len(wordy) > 0.2 * len(cells) else "WARN", "table cells are short (aim for 12 words)", wordy[:6],
           "A cell holding a sentence means the table should be a list or prose.")
    wide = [f"line {n}: {max(len(r) for r in rows)} columns" for n, rows in doc["tables"] if rows and max(len(r) for r in rows) > 5]
    report("WARN", "tables have 5 columns or fewer", wide, "Split the table.")
    sections = max(1, sum(1 for _ in doc["headings"]) - 1)
    report("WARN", "tables are under half of the sections",
           [f"{len(doc['tables'])} tables in {sections} sections"] if len(doc["tables"]) > max(3, 0.5 * sections) and not slides else [],
           "Vary the shape: list, figure, prose, diagram.")

    # 8. AI-sounding wording.
    low = all_text.lower()
    infl = sorted({w_ for w_ in INFLATED if re.search(rf"\b{w_}\b", low)})
    report("FAIL" if len(infl) > 2 else "WARN", "no inflated words", infl, "Use the plain word or the fact.")
    ru = [p for p in RUN_UPS if p in low] + [m.group(0) for pat in SELF_TALK for m in re.finditer(pat, low)]
    report("FAIL", "no run-ups or text about the document", ru[:6], "Start with the point.")
    ct = [m.group(0) for pat in CONTRAST for m in re.finditer(pat, low)]
    report("WARN", "no not-X-but-Y staging", ct[:6], "State the point directly unless it corrects a real belief.")

    # 9. Works-claims need pasted proof or a plain 'not verified'.
    claims = re.search(r"\b(tests? pass(ed|es)?|\d+ (of \d+ )?tests? pass|all green|works as expected)\b", low)
    proof = any(re.search(r"(passed|PASSED|failed|ok|error|\d+ tests?)", body) for _, lang, body in doc["fences"] if lang != "mermaid")
    unverified = re.search(r"\b(not verified|unverified|not tested|untested|not checked)\b", low)
    report("WARN", "a works-claim has pasted proof or says 'not verified'",
           ["claim found, but no pasted output and no 'not verified'"] if claims and not (proof or unverified) else [],
           "Paste the real output in a code block next to the claim.")

    # 10. Slide-like or over-coloured reading pages (HTML only).
    if is_html and not slides:
        css = doc.get("css", "")
        giant = sorted({int(float(x)) for x in re.findall(r"font-size:\s*(?:clamp\([^)]*?,\s*)?(\d+(?:\.\d+)?)px", css) if float(x) > 60})
        screens = re.findall(r"min-height:\s*(?:min\()?100(?:s|d|l)?vh", css)
        report("FAIL", "reading layout, not slides", [f"type at {giant}px"] * bool(giant) + [f"{len(screens)} full-screen sections"] * bool(screens),
               "No giant numbers, hero bands or one-idea-per-screen sections.")
        fills = re.findall(r"background(?:-color)?:\s*(?:color-mix\([^;]*?var\(--(?!bg|soft|line|panel|fg|ink|muted|canvas|sheet)[\w-]+\)|var\(--(?!bg|soft|line|panel|fg|ink|muted|canvas|sheet)[\w-]+\))", css)
        report("WARN", "colour is restrained (neutral surfaces, one accent)", [f"{len(fills)} coloured fills"] if len(fills) > 8 else [],
               "Use neutral surfaces. Keep extra hues for meaning, as small markers.")

    # 11. Plans: smallest version first, every step verifiable, extras parked (plans.md).
    if plan and not is_html:
        out.extend(plan_checks(text, doc))
    return out


SPECULATIVE = (r"\b(framework|plugin|pluggable|extensib\w*|future[- ]proof\w*|configurab\w*|registry|"
               r"abstraction|base class|generic\w*|scalab\w*|strategy pattern|microservice\w*)\b")
AFTER_STEPS = re.compile(r"later|not doing|out of scope|non-goals?|decision|open question|noticed|risk", re.I)
VERIFY = re.compile(r"verif|check|test|done when|confirm|expect|prove|run ", re.I)


def plan_checks(text, doc):
    """Checks for a plan document. Returns (level, name, hits, why) tuples."""
    out = []
    heads = doc["headings"]
    parked = [n for n, h in heads if re.search(r"not doing|out of scope|non-goals?|won'?t do", h, re.I)]
    out.append(("FAIL" if not parked else "PASS", "plan has a 'Not doing' section",
                ["no heading like 'Not doing' or 'Out of scope'"] if not parked else [],
                "Park cut ideas with a reason, so they do not creep into the steps."))
    cutoff = min([n for n, h in heads if AFTER_STEPS.search(h)] or [10 ** 9])
    steps = [(n, t) for n, t in doc["steps"] if n < cutoff]
    unverified = [f"line {n}: {t[:60]}..." for n, t in steps if not VERIFY.search(t)]
    out.append(("FAIL" if steps and len(unverified) > len(steps) / 2 else ("WARN" if unverified else "PASS"),
                "each step says how to verify it", unverified[:6], "Write: step, files touched, then 'verify: ...'."))
    out.append(("WARN" if len(steps) > 7 else "PASS", "the smallest version has about 5 steps",
                [f"{len(steps)} steps before 'Later' or 'Not doing'"] if len(steps) > 7 else [],
                "Move anything the goal can ship without to 'Later'."))
    lines = text.split("\n")
    spec = [f"line {i + 1}: {m.group(0)}" for i, ln in enumerate(lines[:min(cutoff - 1, len(lines))])
            for m in re.finditer(SPECULATIVE, ln, re.I)]
    out.append(("WARN" if spec else "PASS", "no speculative machinery before 'Later'", spec[:6],
                "Each new abstraction, option or dependency needs the requirement that forces it."))
    return out


def run(path, slides=False, plan=False):
    text = open(path, encoding="utf-8").read()
    out = evaluate(text, path.lower().endswith((".html", ".htm")), slides, plan)
    fails = sum(1 for lv, *_ in out if lv == "FAIL")
    warns = sum(1 for lv, *_ in out if lv == "WARN")
    for lv, name, hits, why in out:
        if lv == "PASS":
            continue
        print(f"{lv}  {name}. {why}")
        for x in hits:
            print(f"      {x}")
    print(f"{len(out) - fails - warns} passed, {warns} warnings, {fails} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(run(sys.argv[1], "--slides" in sys.argv, "--plan" in sys.argv))
