#!/usr/bin/env python3
"""Section-by-section ingestion of one source. The script does the bookkeeping; agents read.

    ingest.py map    <source file> <workdir> --profile textbook|paper|legal|notes [--chunk 4]
    ingest.py outline <workdir>                                 the source's structure on one screen: sections, pages, size, abstract
    ingest.py select <workdir> s02,s05|all --why "<purpose>"    read only these sections; the rest is recorded as NOT READ
    ingest.py brief  <workdir> <chunk id> --reader A|B          print the exact brief for a reader agent
    ingest.py check  <workdir>                                  compare reads, clear what a script can, list the rest
    ingest.py third  <workdir>                                  briefs for a verifier's third look at unresolved items
    ingest.py resolve <workdir> <verdicts.json>                 accept what the third look confirmed; list the rest for a person
    ingest.py argbrief <workdir> <section id>                   print the brief for the argument-map agent
    ingest.py argcheck <workdir>                                every evidence pointer must name an accepted item
    ingest.py render <workdir> [--order flow|strength]          markdown, expanding item ids to exact text
    ingest.py tbrief <workdir> <chunk id> --reader A|B          brief for transcribing pages that have no text layer
    ingest.py adopt  <workdir>                                  two agreeing transcriptions become the page text
    ingest.py resection <workdir> "Title=first-last" ...       replace the section list (leave out references)
    ingest.py rollup <workdir>                                  one document map from the section maps
    ingest.py status <workdir>

Workdir layout (all machine-made; never hand-edit):
    map.json                    sections, page ranges, chunks, whether each page has a text layer
    pages/page-0001.txt         page text (poppler)        img/page-0001.png   page image
    items/<chunk>.A.json        reader A's item list       items/<chunk>.B.json   reader B's (hard kinds only,
                                                           or everything when the page has no text layer)
    accepted.json               items that passed: CLEARED by script, or AGREED by two blind reads
    unresolved.json             items for the verifier agent, each with the reason and the page image
    args/<section>.json         the argument map: claims, subclaims, evidence (item ids), warrant, limits
    out/<source>.md             rendered note

Rules the script enforces (measured in _meta/bench/RESULTS.md):
  - quotations, citations and numbers in sentences: CLEARED only if on the cited page; else UNRESOLVED.
  - tables and equations: never cleared by script; accepted only when two blind reads give the same value.
  - pages with no text layer (scans, handwriting): everything is read twice.
  - nothing is ever marked wrong by the script. UNRESOLVED means "a reader must look".
"""
import collections, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clearcheck as cc
import compare_items as ci

def tool(name):
    for d in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"):
        if os.path.exists(os.path.join(d, name)): return os.path.join(d, name)
    return name

def opt(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default

def jload(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default

def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w"), indent=1, ensure_ascii=False)

def page_text(w, n):
    p = os.path.join(w, "pages", "page-%04d.txt" % n)
    return open(p, errors="replace").read() if os.path.exists(p) else ""

def usable_text(t):
    """Is this page's text layer good enough to check quotations against? A page whose text is missing OR garbled
    (scrambled letters, doubled glyphs, wrong encoding, a bad OCR layer baked into the PDF) is treated exactly like
    a scan: its text is ignored and the page image is read twice. The legibility test is extract.py's."""
    if len(re.findall(r"[A-Za-z]{3,}", t)) < 25: return False
    try:
        import extract
        return bool(extract.check(t)[0])
    except Exception:
        return True

# ---------------------------------------------------------------- structure
NAMED = r"abstract|introduction|background|related work|literature review|preliminaries|model|theory|data|methods?|methodology|materials and methods|experiments?|empirical strategy|results|findings|evaluation|analysis|discussion|limitations|conclusions?|concluding remarks|references|bibliography|appendix(?: [A-Z0-9])?|acknowledge?ments?"
LEGAL_H = r"syllabus|per curiam|opinion of the court|(?:[A-Z][A-Za-z.' ]+, (?:C\. ?J|J+)\., (?:concurring|dissenting)[^\n]{0,60})|opinion of [A-Z][A-Za-z]+, (?:C\. ?)?J\.|order|judgment|facts|procedural history|standard of review|analysis|disposition"

ROMAN = r"(?:I{1,3}|IV|VI{0,3}|IX|X{1,2}|XI{1,3})"
OPIN = r"syllabus|per curiam|opinion of the court|opinion of [A-Z][A-Za-z]+, (?:C\. ?)?J\.|[A-Z][A-Za-z]+, (?:C\. ?J|J+)\., (?:concurring|dissenting)[A-Za-z ,]{0,40}"

def headings(text, legal=False):
    """Headings on one page, from its text alone, as (kind, number, title). Deliberately strict: a missed heading
    only makes a section longer, while a false one would cut a section in the wrong place."""
    out = []
    for line in text.splitlines():
        t = line.strip()
        if not (1 <= len(t) <= 80) or t.endswith((",", ";")): continue
        if legal:
            if re.fullmatch(OPIN, t, re.I) and len(t) <= 60: out.append(("opinion", None, t)); continue
            if re.fullmatch(ROMAN, t): out.append(("part", None, t)); continue
            if re.match(r"^§\s?\d+[\w-]*\.\s+[A-Z]", t) and not re.search(r'["“”?]', t) and len(t.split()) <= 12: out.append(("named", None, t)); continue
            continue
        m = re.match(r"^(\d{1,2})\.?\s+([A-Z][A-Za-z][^\n]{1,70})$", t)
        if m and not t.endswith(".") and len(t.split()) <= 10 and int(m.group(1)) <= 20: out.append(("num", int(m.group(1)), t)); continue
        m = re.match(r"^(\d{1,2})\.(\d{1,2})\.?\s+([A-Z][A-Za-z][^\n]{1,70})$", t)
        if m and not t.endswith(".") and len(t.split()) <= 12: out.append(("sub", None, t)); continue
        if re.match(r"^%s\.\s+[A-Z][A-Za-z][^\n]{1,70}$" % ROMAN, t) and not t.endswith(".") and len(t.split()) <= 10: out.append(("named", None, t)); continue
        if re.fullmatch(r"(?:\d{1,2}\.?\s+)?(?:%s)" % NAMED, t, re.I) and (t[0].isupper() or t[0].isdigit()): out.append(("named", None, t))
    return out

def structure_text(w, i, haslayer):
    """Text used ONLY to find headings and the abstract. For a page with no text layer this is a quick local OCR
    (tesseract, if installed): good enough to find a heading, never used as the page's content."""
    if haslayer: return page_text(w, i)
    p = os.path.join(w, "ocr", "page-%04d.txt" % i)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True); img = os.path.join(w, "img", "page-%04d.png" % i); t = ""
        try:
            if os.path.exists(img): t = subprocess.run(["tesseract", img, "-", "--psm", "3"], capture_output=True, text=True, timeout=60).stdout
        except Exception: t = ""
        open(p, "w").write(t)
    return open(p, errors="replace").read()

def merge_starts(starts, first, last):
    """(page, title) starts -> sections in which each page belongs to exactly one section. A section ends on the page
    before the next start's page; starts that share a page are merged, so no page is ever read for two sections."""
    secs = []
    for pg, title in starts:
        if secs and secs[-1]["pages"][0] == pg:
            if title.lower() not in secs[-1]["title"].lower(): secs[-1]["title"] = (secs[-1]["title"] + " / " + title)[:90]
            continue
        secs.append({"title": title[:90], "pages": [pg, pg]})
    for k, sc in enumerate(secs): sc["pages"][1] = (secs[k + 1]["pages"][0] - 1) if k + 1 < len(secs) else last
    if secs and secs[0]["pages"][0] > first: secs.insert(0, {"title": "front matter", "pages": [first, secs[0]["pages"][0] - 1]})
    for k, sc in enumerate(secs): sc["id"] = "s%02d" % (k + 1)
    return secs

def sections_from_headings(w, first, last, haslayer, legal):
    hs = [(i, h) for i in range(first, last + 1) for h in headings(structure_text(w, i, haslayer[i]), legal)]
    starts = []
    if legal:
        cur = None                                   # opinions print their name at the top of every page: only a change counts
        for i, (kind, _, title) in hs:
            if kind == "opinion":
                if cur is None or title.lower() != cur.lower(): cur = title; starts.append((i, title))
            elif kind == "part" and cur: starts.append((i, "%s, part %s" % (cur, title)))
            elif kind == "named": starts.append((i, title))
    else:
        lastnum = 0
        for i, (kind, num, title) in hs:
            if kind == "num":
                if num != lastnum + 1: continue      # numbered headings must count up: 1, 2, 3
                lastnum = num
            elif kind == "sub": continue
            starts.append((i, title))
        if len(starts) < 3: starts = [(i, t) for i, (kind, _, t) in hs if kind in ("sub", "named")]
    seen = set(); starts = [x for x in starts if not (x in seen or seen.add(x))]
    return merge_starts(starts, first, last) if len(starts) >= 3 else None

def cmd_outline():
    w = os.path.abspath(sys.argv[2]); m = load_map(w); a0, b0 = m["pages"]; scanned = set(m["no_text_layer"])
    sel = m.get("selected"); legal = m["profile"] == "legal"
    front = "\n".join(structure_text(w, i, i not in scanned) for i in range(a0, min(b0, a0 + 1) + 1))
    ab = None; mh = re.search(r"(?m)^\s*(?:A\s?b\s?s\s?t\s?r\s?a\s?c\s?t|Summary)\b[\s:.—-]*", front)
    if mh:
        body = front[mh.end():mh.end() + 1600]
        cut = re.search(r"(?i)\n\s*(?:1\.?|I\.)?\s*introduction\b|\n\s*keywords?\b|\n\s*jel\b|\n\s*\n\s*\n|\x0c", body)
        body = body[:cut.start()] if cut else body[:body.rfind(". ") + 1]
        if len(body) >= 200: ab = re.sub(r"\s+", " ", body).strip()[:900]
    print("%s  |  %d pages  |  profile %s  |  sections %s" % (os.path.basename(m["source"]), b0 - a0 + 1, m["profile"], m["sections_from"].split(":")[0]))
    if ab: print("\nAbstract (from page text; read the page before quoting it):\n  " + ab)
    elif not legal: print("\nNo abstract heading found: read page %d for what the source is about." % a0)
    print("\n  id   pages    words  tables figs  eqs  scan  agents  title")
    tot = 0
    for sc in m["sections"]:
        a, b = sc["pages"]; txt = "\n".join(structure_text(w, i, i not in scanned) for i in range(a, b + 1))
        nch = sum(1 for c in m["chunks"] if c["section"] == sc["id"]); ag = 2 * nch + 1; tot += ag
        print("  %s %s  %3d-%-3d %6d  %5d %5d %4d  %4s  %6d  %s" % (sc["id"], "*" if sel and sc["id"] in sel else " ", a, b, len(txt.split()), len(set(re.findall(r"\bTable\s+(\d+|[IVX]+)\b", txt))),
              len(set(re.findall(r"\bFig(?:ure|\.)\s+(\d+)\b", txt))), len(re.findall(r"\(\d{1,3}\)\s*$", txt, re.M)), sum(1 for i in range(a, b + 1) if i in scanned) or "", ag, sc["title"]))
    print("\nReading everything: about %d agents (two readers per chunk plus one argument map per section)." % tot)
    if sel: print("Selected (*): %s. Purpose: %s" % (", ".join(sel), m.get("why", "")))
    else: print("Next: pick the sections the task needs and run  ingest.py select <workdir> s02,s05 --why \"<what this is for>\"  (or `all`).\nCounts come from page text and are a guide to where the tables and equations are, not a record of them.")

def cmd_select():
    w = os.path.abspath(sys.argv[2]); m = jload(os.path.join(w, "map.json")); want = sys.argv[3]; why = opt("--why")
    if not m: sys.exit("no map.json in %s" % w)
    if not why: sys.exit("--why is required: one line on what this reading is for (it is printed on the note)")
    ids = [s_["id"] for s_ in m["sections"]]; sel = ids if want == "all" else [x.strip() for x in want.split(",") if x.strip()]
    bad = [x for x in sel if x not in ids]
    if bad: sys.exit("no such section: %s (have: %s)" % (", ".join(bad), ", ".join(ids)))
    m["selected"], m["why"] = sel, why; jdump(m, os.path.join(w, "map.json"))
    pages = sum(s_["pages"][1] - s_["pages"][0] + 1 for s_ in m["sections"] if s_["id"] in sel); nch = sum(1 for c in m["chunks"] if c["section"] in sel)
    print("selected %d of %d sections: %d pages, %d chunks, about %d agents. Chunks to read: %s" % (len(sel), len(ids), pages, nch, 2 * nch + len(sel), " ".join(c["id"] for c in m["chunks"] if c["section"] in sel)))
    if 2 * nch + len(sel) > 10: print("Run at most 10 agents at a time; start the next when one finishes.")
    skipped = [s_ for s_ in m["sections"] if s_["id"] not in sel]
    if skipped: print("NOT READ (nothing from these pages may be cited or summarised): " + "; ".join("%s pp. %d-%d" % (s_["title"], s_["pages"][0], s_["pages"][1]) for s_ in skipped))

LIMIT_PAGES = 20
def selected_chunks(m):
    sel = m.get("selected")
    return [c for c in m["chunks"] if sel is None or c["section"] in sel]

# ---------------------------------------------------------------- map
def cmd_map():
    src, w = os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    profile = opt("--profile"); chunk = int(opt("--chunk", "4"))
    if not profile or not os.path.exists(os.path.join(HERE, "profiles", profile + ".json")):
        sys.exit("give --profile, one of: " + ", ".join(sorted(f[:-5] for f in os.listdir(os.path.join(HERE, "profiles")) if f.endswith(".json") and not f.startswith("citation"))))
    if not src.lower().endswith(".pdf"):
        sys.exit("map takes a PDF. Convert other formats to PDF first (Word and slides print to PDF without loss).")
    os.makedirs(os.path.join(w, "pages"), exist_ok=True); os.makedirs(os.path.join(w, "img"), exist_ok=True)
    info = subprocess.run([tool("pdfinfo"), src], capture_output=True, text=True).stdout
    m = re.search(r"Pages:\s+(\d+)", info)
    if not m: sys.exit("cannot read the PDF's page count")
    n = int(m.group(1)); first = int(opt("--first", "1")); last = min(n, int(opt("--last", str(n))))
    haslayer = {}
    for i in range(first, last + 1):
        t = subprocess.run([tool("pdftotext"), "-f", str(i), "-l", str(i), src, "-"], capture_output=True, text=True, errors="replace").stdout
        open(os.path.join(w, "pages", "page-%04d.txt" % i), "w").write(t)
        haslayer[i] = usable_text(t)
        png = os.path.join(w, "img", "page-%04d" % i)
        if not os.path.exists(png + ".png"):
            subprocess.run([tool("pdftoppm"), "-r", "130", "-png", "-f", str(i), "-l", str(i), "-singlefile", src, png], capture_output=True)
    # sections: from the PDF's own outline when it has one, else fixed-size sections
    sections = []
    try:
        out = subprocess.run([sys.executable, "-c", "import pymupdf,sys,json;print(json.dumps(pymupdf.open(sys.argv[1]).get_toc()))", src], capture_output=True, text=True)
        toc = [t for t in json.loads(out.stdout) if t[0] <= 2 and first <= t[2] <= last] if out.returncode == 0 else []
    except Exception:
        toc = []
    if len(toc) >= 2:
        top = [t for t in toc if t[0] == 1]
        use = top if len(top) >= 3 else toc
        sections = merge_starts([(pg, title.strip()) for lvl, title, pg in use], first, last)
        how = "from the PDF outline"
    else:
        hs = sections_from_headings(w, first, last, haslayer, profile == "legal")
        if hs: sections, how = hs, "from headings found in the page text (check them: edit with `resection` if one is wrong)"
    if not sections:
        per = int(opt("--section-pages", "8"))
        for a in range(first, last + 1, per):
            sections.append({"id": "s%02d" % (len(sections) + 1), "title": "pages %d-%d" % (a, min(last, a + per - 1)), "pages": [a, min(last, a + per - 1)]})
        how = "fixed %d-page sections (the PDF has no outline): rename or re-cut them in map.json, then rerun nothing else" % per
    chunks = []
    for s in sections:
        a, b = s["pages"]
        for c0 in range(a, b + 1, chunk):
            chunks.append({"id": "%s.c%02d" % (s["id"], (c0 - a) // chunk + 1), "section": s["id"], "pages": [c0, min(b, c0 + chunk - 1)]})
    jdump({"source": src, "profile": profile, "pages": [first, last], "sections": sections, "chunks": chunks,
           "no_text_layer": [i for i in range(first, last + 1) if not haslayer[i]], "sections_from": how}, os.path.join(w, "map.json"))
    print("%d pages, %d sections (%s), %d chunks of up to %d pages; %d pages have no text layer" % (last - first + 1, len(sections), how, len(chunks), chunk, sum(1 for v in haslayer.values() if not v)))
    for s in sections: print("  %s  pp. %d-%d  %s" % (s["id"], s["pages"][0], s["pages"][1], s["title"]))
    if last - first + 1 > LIMIT_PAGES: print("More than %d pages: run `ingest.py outline`, then `ingest.py select` with the sections the task needs. Readers will not start before that." % LIMIT_PAGES)
    else: print("Confirm or edit the sections in map.json before any reader runs. `ingest.py outline` shows where the tables and equations are.")

# ---------------------------------------------------------------- brief
def load_map(w):
    m = jload(os.path.join(w, "map.json"))
    if not m: sys.exit("no map.json in %s: run `ingest.py map` first" % w)
    m["profile_def"] = json.load(open(os.path.join(HERE, "profiles", m["profile"] + ".json")))
    return m

def cmd_brief():
    w = os.path.abspath(sys.argv[2]); cid = sys.argv[3]; reader = opt("--reader", "A")
    m = load_map(w); ch = next((c for c in m["chunks"] if c["id"] == cid), None)
    if not ch: sys.exit("no chunk %s" % cid)
    if m.get("selected") is None and m["pages"][1] - m["pages"][0] + 1 > LIMIT_PAGES:
        sys.exit("this source has %d pages and no sections are selected. Run `ingest.py outline %s`, then `ingest.py select` (use `all` to read everything on purpose)." % (m["pages"][1] - m["pages"][0] + 1, w))
    if m.get("selected") is not None and ch["section"] not in m["selected"]:
        sys.exit("chunk %s is in a section that was not selected. Selected: %s" % (cid, ", ".join(m["selected"])))
    pd = m["profile_def"]; a, b = ch["pages"]
    scanned = [p for p in range(a, b + 1) if p in m["no_text_layer"]]
    if reader == "A" or len(scanned) == b - a + 1:
        types = pd["types"]; scope = "every type below"
    else:
        types = [t for t in pd["types"] if t["kind"] in pd["read_twice"]]; scope = "ONLY the types below (tables, equations, and anything handwritten or marked on the page); skip everything else"
        if scanned: scope += ". EXCEPT on page(s) %s, which have no text layer: there, list every type in the profile" % ", ".join(map(str, scanned)); types = pd["types"]
    out_path = os.path.join(w, "items", "%s.%s.json" % (cid, reader))
    imgs = "\n".join("  page %d: %s" % (p, os.path.join(w, "img", "page-%04d.png" % p)) for p in range(a, b + 1))
    print(f"""READER {reader}. Single segment: chunk {cid} of one source, pages {a} to {b}. Do not go outside these pages.

Read each page IMAGE below with the Read tool, one at a time. Read nothing else: not the page text files, not other readers' output, not any other file. Another reader is doing this independently and a script will compare the two lists, so do not guess what they will write.
{imgs}

No-inference rules: copy characters exactly as printed or written (same digits, decimal places, spelling; "percent" if it says percent, "%" if it says %). Never correct, complete, round or tidy. If something cannot be read with certainty, leave it out of the items and name it in "unreadable". Nothing from memory about this document or its subject.

List {scope}. {pd['note']}
""" + "\n".join("- type \"%s\" (kind %s): %s" % (t["type"], t["kind"], t["rule"]) for t in types) + f"""

Write ONE JSON file with the Write tool at exactly this path:
  {out_path}
Its content: {{"chunk": "{cid}", "reader": "{reader}", "unreadable": "...", "items": [ ... ]}} where each item is
  {{"type": "<profile type>", "kind": "<kind>", "page": <page number>, "value": "<exact>", "context": "<as the rule says>", "row": "<table cells only>", "col": "<table cells only>"}}
Items in page order, top to bottom. If a type does not occur on these pages, add it to a top-level list "none": ["type", ...] instead of inventing one.

Then reply with one line: the file path, the number of items per type, and anything unreadable. An independent verification step follows; do not describe your list as verified.""")

# ---------------------------------------------------------------- check
def cmd_check():
    w = os.path.abspath(sys.argv[2]); m = load_map(w); pd = m["profile_def"]
    twice = set(pd["read_twice"]); accepted, unresolved, report = [], [], []
    stats = collections.Counter()
    for ch in selected_chunks(m):
        A = jload(os.path.join(w, "items", ch["id"] + ".A.json")); B = jload(os.path.join(w, "items", ch["id"] + ".B.json"))
        if not A:
            report.append("%s  MISSING reader A" % ch["id"]); stats["chunks_missing"] += 1; continue
        if B is None:
            # reader B is never optional: on a page with a text layer B lists only tables and equations, and that
            # list is the only thing that catches a table or equation reader A overlooked (pathway test, 2026-12-01)
            report.append("%s  MISSING reader B (every chunk is read twice; B lists only the hard kinds on text pages)" % ch["id"]); stats["chunks_missing"] += 1
        a_items = [dict(i, chunk=ch["id"]) for i in A.get("items", []) if isinstance(i, dict) and i.get("value")]
        bad_pages = [i for i in a_items if not (isinstance(i.get("page"), int) and ch["pages"][0] <= i["page"] <= ch["pages"][1])]
        for i in bad_pages:
            unresolved.append(dict(i, reason="page number outside this chunk")); stats["unresolved"] += 1
        a_items = [i for i in a_items if i not in bad_pages]
        b_items = [dict(i, chunk=ch["id"]) for i in (B or {}).get("items", []) if isinstance(i, dict) and i.get("value")]
        for pg in range(ch["pages"][0], ch["pages"][1] + 1):
            scanned = pg in m["no_text_layer"]; txt = page_text(w, pg)
            pa = [i for i in a_items if i["page"] == pg]; pb = [i for i in b_items if i.get("page") == pg]
            hard_a = [i for i in pa if scanned or i.get("kind") in twice]
            soft_a = [i for i in pa if not (scanned or i.get("kind") in twice)]
            for it in soft_a:
                st, why = cc.check(it, txt)
                if st != cc.CLEARED and it.get("kind") == "quote":
                    # a sentence that runs over the page break: its start must be on this page and the rest on the next
                    # (footnotes and running heads sit between the two halves, so the halves are matched separately)
                    q = cc.squash(it.get("value") or "").strip(".,;:\"'"); t1, t2 = cc.squash(txt), cc.squash(page_text(w, pg + 1))
                    words = (it.get("value") or "").split()
                    for k in range(2, len(words) - 1):
                        a_, b_ = cc.squash(" ".join(words[:k])), cc.squash(" ".join(words[k:])).strip(".,;:\"'")
                        if len(a_) >= 15 and len(b_) >= 15 and a_ in t1 and b_ in t2:
                            st, why = cc.CLEARED, "starts on this page and continues on the next"
                            it = dict(it, spans_pages=[pg, pg + 1]); break
                if st == cc.CLEARED: accepted.append(dict(it, accepted_by="script: on the page")); stats["cleared"] += 1
                else: unresolved.append(dict(it, reason="script could not clear: " + why)); stats["unresolved"] += 1
            if hard_a or pb:
                if B is None:
                    for it in hard_a: unresolved.append(dict(it, reason="needs a second blind read (no reader B file)")); stats["unresolved"] += 1
                    continue
                hard_b = [i for i in pb if scanned or i.get("kind") in twice]
                agreed, only_a, only_b = ci.compare(hard_a, hard_b)
                for it in agreed: accepted.append(dict(it, accepted_by="two blind reads agree")); stats["agreed"] += 1
                for it in only_a: unresolved.append(dict(it, reason="only reader A has this")); stats["unresolved"] += 1
                for it in only_b: unresolved.append(dict(it, reason="only reader B has this")); stats["unresolved"] += 1
        # coverage: each profile type appears, or is declared absent
        seen = {i.get("type") for i in a_items} | set(A.get("none") or [])
        miss = [t["type"] for t in pd["types"] if t["type"] not in seen]
        if miss: report.append("%s  reader A neither listed nor ruled out: %s" % (ch["id"], ", ".join(miss))); stats["coverage_gaps"] += 1
    # stable ids
    counts = collections.Counter()
    for it in accepted:
        counts[it["chunk"]] += 1; it["id"] = "%s.i%03d" % (it["chunk"], counts[it["chunk"]])
    for it in unresolved:
        it["image"] = os.path.join(w, "img", "page-%04d.png" % it["page"]) if isinstance(it.get("page"), int) else None
    jdump(accepted, os.path.join(w, "accepted.json")); jdump(unresolved, os.path.join(w, "unresolved.json"))
    for r in report: print(r)
    tot = stats["cleared"] + stats["agreed"] + stats["unresolved"]
    print("%d items: %d cleared by script, %d agreed by two reads, %d unresolved (%.0f%% need a reader)%s" % (
        tot, stats["cleared"], stats["agreed"], stats["unresolved"], 100 * stats["unresolved"] / max(1, tot),
        "; %d chunk(s) missing; %d coverage gap(s)" % (stats["chunks_missing"], stats["coverage_gaps"]) if (stats["chunks_missing"] or stats["coverage_gaps"]) else ""))
    by = collections.Counter((i.get("kind"), i["reason"].split(":")[0]) for i in unresolved)
    for (k, r), n in sorted(by.items(), key=lambda x: -x[1])[:8]: print("   unresolved %-10s %-45s %d" % (k, r, n))
    sys.exit(1 if stats["chunks_missing"] else 0)

# ---------------------------------------------------------------- argument map
def cmd_argbrief():
    w = os.path.abspath(sys.argv[2]); sid = sys.argv[3]; m = load_map(w)
    s = next((x for x in m["sections"] if x["id"] == sid), None)
    if not s: sys.exit("no section %s" % sid)
    acc = [i for i in (jload(os.path.join(w, "accepted.json")) or []) if i["chunk"].startswith(sid + ".")]
    inv = os.path.join(w, "args", sid + ".items.txt"); os.makedirs(os.path.dirname(inv), exist_ok=True)
    with open(inv, "w") as f:
        for i in acc:
            f.write("%s | p.%s | %s | %s%s\n" % (i["id"], i["page"], i.get("type"), (i["value"] or "").replace("\n", " ")[:400],
                                                 (" [row: %s | col: %s]" % (i.get("row", ""), i.get("col", ""))) if i.get("kind") == "table_cell" else (" (%s)" % i.get("context", "") if i.get("context") else "")))
    a, b = s["pages"]
    print(f"""Single segment: section {sid} ("{s['title']}"), pages {a} to {b}, of one source. This is the argument-map step.

Read, in this order:
  1. The item inventory: {inv}   ({len(acc)} accepted items, each already matched to its page)
  2. The page images for pages {a} to {b} in {os.path.join(w, 'img')} (page-NNNN.png), to follow the reasoning.

Write the section's argument as a JSON file with the Write tool at exactly:
  {os.path.join(w, 'args', sid + '.json')}
Shape:
{{"section": "{sid}", "thesis": "one sentence: what this section establishes",
 "claims": [{{"id": "{sid}.k1", "text": "the claim in one plain sentence",
             "flow": 1, "strength": 1,
             "evidence": ["<item id>", "..."],
             "warrant": "why that evidence supports this claim, including any assumption it needs",
             "limits": "what this does not show, or counter-evidence in the section; empty string if none",
             "depends_on": ["<claim id this one builds on>", "..."]}}]}}

No-inference rules:
- "evidence" may contain ONLY item ids from the inventory. If a claim rests on something that is not in the inventory, do not cite it: put it in a top-level list "missing_evidence": [{{"claim": "<id>", "what": "...", "page": N}}] instead.
- A claim's text may restate, never extend: no number, name or strength of wording that its evidence items do not carry.
- "flow" is the order the section itself builds the argument (1 = first step; for a derivation or a legal argument this is the logical order). "strength" ranks claims by how well their evidence supports them (1 = strongest). They are separate numbers; do not copy one into the other.
- If the section has no argument (a table of data, a list of exercises), write "claims": [] and say so in "thesis".

Reply with one line: the file path, the number of claims, and the number of missing-evidence entries. An independent verifier will check each claim against its evidence.""")

def cmd_argcheck():
    w = os.path.abspath(sys.argv[2]); m = load_map(w)
    items = {i["id"]: i for i in (jload(os.path.join(w, "accepted.json")) or [])}
    ids = set(items)
    bad = 0; n = 0
    for s in m["sections"]:
        a = jload(os.path.join(w, "args", s["id"] + ".json"))
        if a is None: print("%s  no argument map" % s["id"]); continue
        cids = {c.get("id") for c in a.get("claims", [])}
        for c in a.get("claims", []):
            n += 1
            for e in c.get("evidence", []):
                if e not in ids: print("%s  claim %s cites %r, which is not an accepted item" % (s["id"], c.get("id"), e)); bad += 1
            if not c.get("evidence"): print("%s  claim %s has no evidence" % (s["id"], c.get("id"))); bad += 1
            kinds = {items[e].get("kind") for e in c.get("evidence", []) if e in items}
            if kinds and kinds <= {"name"}:
                print("%s  claim %s rests only on citations; a citation names a source but does not state the point. Add the sentence that states it, or move the claim to missing_evidence" % (s["id"], c.get("id"))); bad += 1
            for d in c.get("depends_on", []) or []:
                if d not in cids: print("%s  claim %s depends on unknown claim %r" % (s["id"], c.get("id"), d)); bad += 1
            if not isinstance(c.get("flow"), int) or not isinstance(c.get("strength"), int): print("%s  claim %s lacks flow/strength numbers" % (s["id"], c.get("id"))); bad += 1
            if not (c.get("warrant") or "").strip(): print("%s  claim %s has no warrant" % (s["id"], c.get("id"))); bad += 1
    print("%d claims checked, %d problems" % (n, bad)); sys.exit(1 if bad else 0)

# ---------------------------------------------------------------- render
def cmd_render():
    w = os.path.abspath(sys.argv[2]); m = load_map(w); order = opt("--order", "flow")
    items = {i["id"]: i for i in (jload(os.path.join(w, "accepted.json")) or [])}
    L = ["# %s" % os.path.basename(m["source"]), "", "Rendered by `ingest.py render --order %s`. Every quoted item was cleared by script or agreed by two blind reads. Do not edit: regenerate." % order, ""]
    for s in m["sections"]:
        a = jload(os.path.join(w, "args", s["id"] + ".json"))
        if not a: continue
        L += ["## %s (pp. %d-%d)" % (s["title"], s["pages"][0], s["pages"][1]), "", a.get("thesis", ""), ""]
        for c in sorted(a.get("claims", []), key=lambda c: c.get(order, 0)):
            L.append("%d. **%s**" % (c.get(order, 0), c.get("text", "")))
            for e in c.get("evidence", []):
                it = items.get(e)
                if not it: L.append("   - `%s` MISSING ITEM" % e); continue
                v = it["value"].replace("\n", " ")
                lab = ("%s, row %s, column %s" % (it.get("context", ""), it.get("row", ""), it.get("col", ""))) if it.get("kind") == "table_cell" else it.get("context", "")
                L.append("   - %s%s (p. %s) `%s`" % (("\"%s\"" % v) if it.get("kind") == "quote" else ("$%s$" % v if it.get("kind") == "equation" else v), (" — " + lab) if lab else "", it["page"], e))
            if c.get("warrant"): L.append("   - Why it follows: %s" % c["warrant"])
            if c.get("limits"): L.append("   - Limits: %s" % c["limits"])
            if c.get("depends_on"): L.append("   - Builds on: %s" % ", ".join(c["depends_on"]))
        L.append("")
    skipped = [x for x in m["sections"] if m.get("selected") is not None and x["id"] not in m["selected"]]
    if skipped:
        L += ["## Not read", "", "Read for: %s. The sections below were not read. Nothing from these pages may be cited or summarised from this note." % m.get("why", ""), ""]
        L += ["- %s (pp. %d-%d)" % (x["title"], x["pages"][0], x["pages"][1]) for x in skipped] + [""]
    out = os.path.join(w, "out", os.path.splitext(os.path.basename(m["source"]))[0] + "." + order + ".md")
    os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "w").write("\n".join(L)); print(out)

# ---------------------------------------------------------------- pages with no text layer
def cmd_tbrief():
    w = os.path.abspath(sys.argv[2]); cid = sys.argv[3]; reader = opt("--reader", "A").lower()
    m = load_map(w); ch = next((c for c in m["chunks"] if c["id"] == cid), None)
    if not ch: sys.exit("no chunk %s" % cid)
    pg = [p for p in range(ch["pages"][0], ch["pages"][1] + 1) if p in m["no_text_layer"]]
    if not pg: sys.exit("chunk %s has no pages without a text layer" % cid)
    d = os.path.join(w, "read-" + reader)
    print(f"""TRANSCRIBER {reader.upper()}. Single segment: chunk {cid}, page(s) {', '.join(map(str, pg))} of one source. These pages are scans or handwriting with no text layer. An independent second transcriber and a comparison script follow, so do not guess what anyone else will write.

Read these page IMAGES with the Read tool, one at a time, and nothing else:
""" + "\n".join("  " + os.path.join(w, "img", "page-%04d.png" % p) for p in pg) + f"""

For each page write one plain-text file with the Write tool, named {d}/page-NNNN.txt (same number as the image).

No-inference rules: transcribe exactly what is on the page, top to bottom, one written line per text line. Same digits, words and spelling, including mistakes; never correct, complete or tidy. Mathematics in plain keyboard text, not LaTeX: fractions a/b, powers ^, products *, binomial coefficients C(n,k), subscripts _ . Marks added by someone else (grader's circles, "Not Graded") go on their own line in square brackets, e.g. [red: Not Graded]. Where something cannot be read with certainty write [unreadable]; NOT VERIFIED guesses are not allowed.

Reply with one line: the file paths and the number of [unreadable] marks.""")

def cmd_adopt():
    """Two transcriptions that agree become the page's text; pages that differ are listed for a third look."""
    import difflib
    w = os.path.abspath(sys.argv[2]); m = jload(os.path.join(w, "map.json")); thr = float(opt("--threshold", "0.97"))
    done, differ, missing = [], [], []
    for p in list(m["no_text_layer"]):
        fa, fb = (os.path.join(w, "read-" + r, "page-%04d.txt" % p) for r in "ab")
        if not (os.path.exists(fa) and os.path.exists(fb)): missing.append(p); continue
        ta, tb = open(fa, errors="replace").read(), open(fb, errors="replace").read()
        na = collections.Counter(cc.canon_number(x.group(0)) for x in cc.NUM_RE.finditer(cc.norm(ta).lower()) if x.group("num"))
        nb = collections.Counter(cc.canon_number(x.group(0)) for x in cc.NUM_RE.finditer(cc.norm(tb).lower()) if x.group("num"))
        wa, wb = re.findall(r"\w+|[^\w\s]", cc.norm(ta).lower()), re.findall(r"\w+|[^\w\s]", cc.norm(tb).lower())
        ratio = difflib.SequenceMatcher(None, wa, wb, autojunk=False).ratio()
        if "[unreadable]" in ta or "[unreadable]" in tb or na != nb or ratio < thr:
            differ.append((p, ratio, dict(na - nb), dict(nb - na)))
        else:
            open(os.path.join(w, "pages", "page-%04d.txt" % p), "w").write(ta); done.append(p)
    m["no_text_layer"] = [p for p in m["no_text_layer"] if p not in done]
    m["transcribed"] = sorted(set(m.get("transcribed", [])) | set(done))
    jdump(m, os.path.join(w, "map.json"))
    print("adopted as page text (two transcriptions agree, every number identical): %s" % (done or "none"))
    for p, r, a, b in differ: print("page %d DIFFERS: similarity %.3f; numbers only in A %s; only in B %s -> verifier with %s" % (p, r, a, b, os.path.join(w, "img", "page-%04d.png" % p)))
    if missing: print("no pair of transcriptions yet for page(s): %s" % missing)
    sys.exit(1 if differ or missing else 0)

def cmd_third():
    """Write one brief per chunk for the verifier's third look at unresolved items."""
    w = os.path.abspath(sys.argv[2]); u = jload(os.path.join(w, "unresolved.json")) or []
    by = collections.defaultdict(list)
    for n, i in enumerate(u):
        i["uid"] = n; by[i.get("chunk", "?")].append(i)
    jdump(u, os.path.join(w, "unresolved.json"))
    for ch, its in sorted(by.items()):
        L = ["# Third look: chunk %s" % ch, "",
             "Each item below was listed by a reader but could not be accepted by script or by two readers agreeing. For each, open the page image named (and the next page's image if a sentence runs over the page break) and decide what the page actually prints.",
             "Verdicts: AS WRITTEN, DIFFERENT (give the exact printed value in page_says), NOT ON PAGE, CANNOT TELL. Where two readers disagree about the same table cell or equation, both appear: mark the correct one AS WRITTEN and the other DIFFERENT.", ""]
        for i in its:
            L += ["## Item %d" % i["uid"], "- page image: %s" % i.get("image"),
                  "- kind: %s%s" % (i.get("kind"), (" | row: %s | column: %s" % (i.get("row", ""), i.get("col", ""))) if i.get("kind") == "table_cell" else ""),
                  "- reader wrote: %s" % (i.get("value") or "").replace("\n", " "), "- described as: %s" % i.get("context", ""), "- why it is here: %s" % i.get("reason", ""), ""]
        os.makedirs(os.path.join(w, "third"), exist_ok=True); open(os.path.join(w, "third", ch + ".md"), "w").write("\n".join(L))
        print("%s  %d item(s) -> %s" % (ch, len(its), os.path.join(w, "third", ch + ".md")))
    print("Give each file to a `verifier` agent. Collect its verdicts as a JSON list of {uid, verdict, page_says} and run: ingest.py resolve <workdir> <verdicts.json>")

def cmd_resolve():
    """Apply third-look verdicts. An item is accepted only if the verifier found it exactly as a reader wrote it,
    so every accepted value has still been read the same way twice. Everything else is listed for a person."""
    w = os.path.abspath(sys.argv[2]); verdicts = jload(sys.argv[3])
    if isinstance(verdicts, dict): verdicts = verdicts.get("items", [])
    u = jload(os.path.join(w, "unresolved.json")) or []; acc = jload(os.path.join(w, "accepted.json")) or []
    byuid = {i.get("uid"): i for i in u}
    if None in byuid: sys.exit("unresolved.json has no uids: run `ingest.py third` first")
    v = {}
    for r in verdicts:
        if r.get("uid") in byuid: v[r["uid"]] = r
    counts = collections.Counter(c["chunk"] for c in acc); moved, human = [], []
    for uid, it in byuid.items():
        r = v.get(uid)
        if r and r.get("verdict") == "AS WRITTEN":
            counts[it["chunk"]] += 1
            a = {k: x for k, x in it.items() if k not in ("reason", "image", "uid")}
            a.update(id="%s.i%03d" % (it["chunk"], counts[it["chunk"]]), accepted_by="third look: verifier found it on the page image as the reader wrote it")
            acc.append(a); moved.append(uid)
        else:
            human.append(dict(it, third_look=(r or {}).get("verdict", "NO VERDICT"), page_says=(r or {}).get("page_says", ""), note=(r or {}).get("note", "")))
    jdump(acc, os.path.join(w, "accepted.json")); jdump(human, os.path.join(w, "unresolved.json"))
    L = ["# Needs a person: %d item(s)" % len(human), "",
         "The script, two readers and a third look did not settle these. Nothing here is in the accepted list. Open the page image and decide.", "",
         "| Page | Kind | A reader wrote | Third look | Third look says the page prints | Image |", "|---|---|---|---|---|---|"]
    for h in human:
        L.append("| %s | %s | %s | %s | %s | %s |" % (h.get("page"), h.get("kind"), (h.get("value") or "").replace("|", "/").replace("\n", " ")[:70], h["third_look"],
                                                 (h.get("page_says") or "").replace("|", "/").replace("\n", " ")[:70], os.path.basename(h.get("image") or "")))
    open(os.path.join(w, "needs-human.md"), "w").write("\n".join(L) + "\n")
    print("%d accepted after the third look; %d left for a person (%s)" % (len(moved), len(human), os.path.join(w, "needs-human.md")))
    if human: print("   left for a person, by verdict:", dict(collections.Counter(h["third_look"] for h in human)))

def cmd_resection():
    """Replace the section list: ingest.py resection <workdir> "Title=first-last" ... (pages not named are left out, e.g. references)."""
    w = os.path.abspath(sys.argv[2]); m = jload(os.path.join(w, "map.json")); chunk = int(opt("--chunk", "4"))
    specs = [a for a in sys.argv[3:] if "=" in a and not a.startswith("--")]
    if not specs: sys.exit('give sections as "Title=first-last"')
    secs = []
    for sp in specs:
        title, rng = sp.rsplit("=", 1); a, b = (int(x) for x in rng.split("-"))
        if not (m["pages"][0] <= a <= b <= m["pages"][1]): sys.exit("pages out of range in %r" % sp)
        if secs and a <= secs[-1]["pages"][1]: sys.exit("sections overlap at %r" % sp)
        secs.append({"id": "s%02d" % (len(secs) + 1), "title": title.strip(), "pages": [a, b]})
    chunks = []
    for sc in secs:
        a, b = sc["pages"]
        for c0 in range(a, b + 1, chunk):
            chunks.append({"id": "%s.c%02d" % (sc["id"], (c0 - a) // chunk + 1), "section": sc["id"], "pages": [c0, min(b, c0 + chunk - 1)]})
    if os.path.isdir(os.path.join(w, "items")) and os.listdir(os.path.join(w, "items")):
        sys.exit("refusing: reader output already exists for the old sections. Use a fresh workdir.")
    m["sections"], m["chunks"], m["sections_from"] = secs, chunks, "set by hand with resection"
    jdump(m, os.path.join(w, "map.json"))
    for sc in secs: print("  %s  pp. %d-%d  %s" % (sc["id"], sc["pages"][0], sc["pages"][1], sc["title"]))
    print("%d sections, %d chunks" % (len(secs), len(chunks)))

def cmd_rollup():
    """Join the section maps into one document map. Pure bookkeeping: no new claims are written here."""
    w = os.path.abspath(sys.argv[2]); m = load_map(w)
    items = {i["id"]: i for i in (jload(os.path.join(w, "accepted.json")) or [])}
    unresolved = jload(os.path.join(w, "unresolved.json")) or []
    L = ["# %s: document map" % os.path.basename(m["source"]), "",
         "Made by `ingest.py rollup` from the section maps. It adds nothing: every line below is a section's own thesis or claim.", "",
         "| Section | Pages | Accepted items | Unresolved | Claims | Steps with no item |", "|---|---|---|---|---|---|"]
    body = []; tot = collections.Counter()
    for sc in m["sections"]:
        a = jload(os.path.join(w, "args", sc["id"] + ".json")) or {}
        na = sum(1 for i in items.values() if i["chunk"].startswith(sc["id"] + ".")); nu = sum(1 for i in unresolved if str(i.get("chunk", "")).startswith(sc["id"] + "."))
        nc = len(a.get("claims", [])); nm = len(a.get("missing_evidence", []) or [])
        tot.update(items=na, unresolved=nu, claims=nc, missing=nm)
        L.append("| %s %s | %d-%d | %d | %d | %d | %d |" % (sc["id"], sc["title"], sc["pages"][0], sc["pages"][1], na, nu, nc, nm))
        body += ["## %s (pp. %d-%d)" % (sc["title"], sc["pages"][0], sc["pages"][1]), "", a.get("thesis", "(no argument map)"), ""]
        for c in sorted(a.get("claims", []), key=lambda c: c.get("flow", 0)):
            body.append("- `%s` %s  (evidence: %d items; strength rank %s)" % (c.get("id"), c.get("text", ""), len(c.get("evidence", [])), c.get("strength")))
        for me in a.get("missing_evidence", []) or []:
            body.append("- NOT IN INVENTORY (p. %s, for %s): %s" % (me.get("page"), me.get("claim"), me.get("what")))
        body.append("")
    L.append("| **Total** | | **%d** | **%d** | **%d** | **%d** |" % (tot["items"], tot["unresolved"], tot["claims"], tot["missing"])); L.append("")
    out = os.path.join(w, "out", os.path.splitext(os.path.basename(m["source"]))[0] + ".map.md")
    os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "w").write("\n".join(L + body)); print(out); print(dict(tot))

def cmd_status():
    w = os.path.abspath(sys.argv[2]); m = load_map(w)
    for ch in m["chunks"]:
        print(ch["id"], "pp.%d-%d" % tuple(ch["pages"]), "A" if os.path.exists(os.path.join(w, "items", ch["id"] + ".A.json")) else "-", "B" if os.path.exists(os.path.join(w, "items", ch["id"] + ".B.json")) else "-")
    for s in m["sections"]: print(s["id"], "argument map:", "yes" if os.path.exists(os.path.join(w, "args", s["id"] + ".json")) else "no")

if __name__ == "__main__":
    cmds = {"outline": cmd_outline, "select": cmd_select, "map": cmd_map, "brief": cmd_brief, "check": cmd_check, "argbrief": cmd_argbrief, "argcheck": cmd_argcheck, "render": cmd_render, "status": cmd_status, "tbrief": cmd_tbrief, "adopt": cmd_adopt, "resection": cmd_resection, "rollup": cmd_rollup, "third": cmd_third, "resolve": cmd_resolve}
    if len(sys.argv) < 3 or sys.argv[1] not in cmds: sys.exit(__doc__)
    cmds[sys.argv[1]]()
