#!/usr/bin/env python3
"""Check that what a note cites is actually on the page it cites. No model involved.

Usage:
    python3 cite_check.py <note.md> <extracted dir> [--offset N | --first-page N] [--strict] [--no-two-read]

<extracted dir> holds page-NNNN.txt files made by extract.py. A citation in the note is
any of: (p. 12)  (p.12)  (pp. 12-14)  (p. 12, 15)  [p. 12], or a bare p.12 / pp. 12-14 as in a table cell. --offset N is added to the
cited number to get the file's page number (book page 65 = PDF page 82 -> --offset 17).
--first-page N is the shortcut for journal articles: the article's first printed page is N
(an article running pp. 1793-1844 -> --first-page 1793). If printed and file page numbers
do not line up, every item fails with NO SUCH PAGE or ELSEWHERE: fix the offset first.

For every line of the note that carries a page citation, the script takes
  - every number on that line (outside the citation itself), and
  - every "quoted passage" of 12+ characters,
and looks for each on the cited page(s). It reports, per item:
  FOUND            on a cited page
  ELSEWHERE p. N   not on the cited page, but on another page (likely a wrong page number)
  NOT FOUND        on no page (invented, derived, or mis-transcribed)
The script refuses unless <extracted dir> is the pages/ folder of an ingest.py work folder
in which every selected chunk has both reads (A and B). --no-two-read skips that, only when
the person asked for it, and the output says so.

Lines with numbers or quotes but no page citation are listed as UNCITED (failures only
with --strict). Exit code 1 if anything is ELSEWHERE or NOT FOUND.

LIMITS. This proves presence, not support: a number can sit on the cited page and still
not mean what the note says. A number the note computed (a sum, a difference) is not on
any page and shows as NOT FOUND; such lines belong in a script that re-derives them, and
can be marked with the word DERIVED on the line to be skipped and listed.
"""
import os, re, sys

CITE = re.compile(r"(?:[\(\[]\s*pp?\.\s*([0-9][0-9,\s\-–—and]*)\s*[\)\]])|(?:(?<![\w(\[])pp?\.\s?([0-9]+(?:\s?[-–—]\s?[0-9]+)?))", re.I)
NUM = re.compile(r"(?<![\w.])[-−]?\$?\d[\d,]*(?:\.\d+)?%?")
QUOTE = re.compile(r"[\"“]([^\"”]{12,})[\"”]")

def norm(t):
    t = t.replace("−", "-").replace("–", "-").replace("—", "-").replace(" ", " ")
    t = t.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", t).lower()

def num_key(tok):
    """Canonical form of a number: no $ or thousands commas, no leading zero, no trailing zeros."""
    t = tok.replace("−", "-").replace("$", "").replace(",", "").rstrip("%")
    neg = t.startswith("-"); t = t.lstrip("-")
    if "." in t:
        a, b = t.split(".", 1); b = b.rstrip("0"); a = a.lstrip("0")
        t = (a or "0") + ("." + b if b else "")
    else:
        t = t.lstrip("0") or "0"
    return ("-" if neg else "") + t

def page_numbers(spec):
    out = []
    for part in re.split(r"[,\s]+|and", spec):
        part = part.strip()
        if not part: continue
        m = re.fullmatch(r"(\d+)\s*[-–—]\s*(\d+)", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if b < a and len(m.group(2)) < len(m.group(1)):      # 112-15 means 112-115
                b = int(m.group(1)[: -len(m.group(2))] + m.group(2))
            out += list(range(a, min(b, a + 60) + 1))
        elif part.isdigit():
            out.append(int(part))
    return out

def two_read_gate(exdir):
    """Every cited source goes through ingest.py with two reads per chunk, whatever its length.
    Returns a refusal message, or "" when the pages belong to an ingest folder whose selected chunks all have both reads."""
    import json
    w = os.path.dirname(os.path.abspath(exdir)); mp = os.path.join(w, "map.json")
    how = "python3 _meta/tools/ingest.py map <source> <workdir>, then outline, select, and brief for readers A and B of every chunk"
    if os.path.basename(os.path.abspath(exdir)) != "pages" or not os.path.exists(mp):
        return "NOT INGESTED: these pages are not in an ingest folder (<workdir>/pages beside map.json).\nRun " + how + ".\nOnly if the person asked to skip the two reads: add --no-two-read."
    m = json.load(open(mp)); sel = m.get("selected")
    miss = ["%s.%s" % (c["id"], r) for c in m["chunks"] if sel is None or c["section"] in sel
            for r in "AB" if not os.path.exists(os.path.join(w, "items", "%s.%s.json" % (c["id"], r)))]
    return ("NOT READ TWICE: missing reads " + ", ".join(miss) + ".\nRun " + how + ".") if miss else ""

def main():
    args = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith("--") and sys.argv[i] not in ("--offset", "--first-page")]
    if len(args) != 2: sys.exit(__doc__)
    note, exdir = args
    off = int(sys.argv[sys.argv.index("--offset") + 1]) if "--offset" in sys.argv else 0
    if "--first-page" in sys.argv:      # the source's first printed page number, e.g. a journal article starting at 1793
        off = 1 - int(sys.argv[sys.argv.index("--first-page") + 1])
    strict = "--strict" in sys.argv
    pages = {}
    for f in os.listdir(exdir):
        m = re.fullmatch(r"page-(\d+)\.txt", f)
        if m:
            raw = open(os.path.join(exdir, f), errors="replace").read()
            pages[int(m.group(1))] = (norm(raw), {num_key(x) for x in NUM.findall(raw.replace("−", "-"))})
    if not pages: sys.exit("no page-NNNN.txt files in " + exdir)
    gate = two_read_gate(exdir)
    if gate and "--no-two-read" not in sys.argv: sys.exit(gate)
    if gate: print("NOT READ TWICE: this source skipped the two-read ingest. Do not call the note verified.\n")
    bad = found = uncited = derived = 0
    in_code = False
    for ln, line in enumerate(open(note, errors="replace"), 1):
        if line.lstrip().startswith("```"): in_code = not in_code; continue
        if in_code or not line.strip(): continue
        cites = [a or b for a, b in CITE.findall(line)]
        body = CITE.sub(" ", line)
        body = re.sub(r"^\s*(#+|\d+[.)]|[-*])\s", " ", body)       # heading marks, list numbers
        nums = [n for n in NUM.findall(body) if any(c.isdigit() for c in n)]
        quotes = QUOTE.findall(body)
        if not nums and not quotes: continue
        if "DERIVED" in line:
            derived += 1; print("L%-4d DERIVED (skipped; needs a script): %s" % (ln, line.strip()[:90])); continue
        if not cites:
            uncited += 1
            print("L%-4d UNCITED  %s" % (ln, line.strip()[:100])); continue
        want = [p + off for spec in cites for p in page_numbers(spec)]
        missing_pages = [p for p in want if p not in pages]
        for p in missing_pages: print("L%-4d NO SUCH PAGE FILE page-%04d.txt" % (ln, p)); bad += 1
        want = [p for p in want if p in pages]
        if not want:
            continue      # nothing to compare against; the missing page is already reported
        for kind, items in (("number", nums), ("quote", quotes)):
            for it in items:
                key = num_key(it) if kind == "number" else norm(it).strip(" .,;:")
                def on(p): return (key in pages[p][1]) if kind == "number" else (key in pages[p][0])
                if any(on(p) for p in want):
                    found += 1; continue
                other = [p for p in sorted(pages) if on(p)]
                bad += 1
                if other:
                    print("L%-4d ELSEWHERE p. %s  %s %r (cited p. %s)" % (ln, ", ".join(str(p - off) for p in other[:4]), kind, it[:60], ", ".join(str(p - off) for p in want)))
                else:
                    print("L%-4d NOT FOUND  %s %r (cited p. %s)" % (ln, kind, it[:60], ", ".join(str(p - off) for p in want)))
    print("\n%d items found on their cited page; %d failed; %d uncited lines; %d DERIVED lines skipped" % (found, bad, uncited, derived))
    sys.exit(1 if bad or (strict and uncited) else 0)

if __name__ == "__main__":
    main()
