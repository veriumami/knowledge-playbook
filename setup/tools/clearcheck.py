"""Clear-only checking of exact items against page text.

The rule this module enforces: it may say CLEARED, and only when the item's value is on
the cited page next to its own context. It never says "wrong". Everything it cannot clear
is UNRESOLVED and belongs to a reader (the verifier agent) with the page in front of it.

    status, reason = check(item, page_text)

item = {"kind": number|table_cell|quote|equation|name, "value": str, "context": str,
        "row": str (table cells), "col": str (table cells)}
"""
import functools, math, re, unicodedata
from decimal import Decimal, InvalidOperation

CLEARED, UNRESOLVED = "CLEARED", "UNRESOLVED"

LIG = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "­": "",
       "−": "-", "–": "-", "—": "-", "‐": "-", "‑": "-", " ": " ",
       "“": '"', "”": '"', "‘": "'", "’": "'", "′": "'", "×": "x", "∗": "*"}
STOP = set("the of and a an to in is that for with as are be by on we or if at it this from which was were has have had not "
           "its their our per each all than then into over under between can may will would should also these those such "
           "table figure panel column row note see eq equation section".split())
MAG = {"thousand": 3, "million": 6, "billion": 9, "trillion": 12, "k": 3, "m": 6, "mm": 6, "bn": 9, "b": 9}
WORDNUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                      "fifteen sixteen seventeen eighteen nineteen twenty".split())}
WORDNUM.update({"thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100})

@functools.lru_cache(maxsize=200000)
def norm(t):
    t = unicodedata.normalize("NFKC", t or "")
    for a, b in LIG.items():
        t = t.replace(a, b)
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)          # hyphenation at a line break
    return t

@functools.lru_cache(maxsize=200000)
def squash(t):
    """Lower-case, no whitespace at all: robust to spacing differences between parsers."""
    return re.sub(r"\s+", "", norm(t).lower())

NUM_RE = re.compile(r"""
    (?P<neg>\(\s*)?                                   # accounting negative "(3.2)"
    (?P<sign>[-+]?)\s*
    (?P<cur>[$€£¥])?\s*
    (?P<num>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)
    (?P<exp>\s*(?:x|\*)\s*10\s*\^?\s*\{?\s*-?\d+\}?|e-?\d+)?
    \s*(?P<close>\))?
    \s*(?P<unit>%|percent(?:age\s+points?)?|per\s+cent|thousand|million|billion|trillion|bn\b|mm\b|[kmb]\b)?
    """, re.X | re.I)

@functools.lru_cache(maxsize=200000)
def canon_number(s):
    """Return a hashable canonical form (Decimal value, is_percent) or None."""
    s = norm(s).strip().lower()
    m = NUM_RE.search(s)
    if not m or not m.group("num"):
        w = re.findall(r"[a-z]+", s)
        if w and w[0] in WORDNUM:                       # "forty percent"
            v = Decimal(WORDNUM[w[0]]); pct = any(x in ("percent", "cent") for x in w[1:3])
            return (v.normalize(), pct)
        return None
    try:
        v = Decimal(m.group("num").replace(",", ""))
    except InvalidOperation:
        return None
    if m.group("exp"):
        e = re.search(r"-?\d+\}?$", m.group("exp").replace(" ", "")); ex = int(e.group(0).rstrip("}")) if e else 0
        v = v.scaleb(ex)
    unit = (m.group("unit") or "").lower().replace("per cent", "percent")
    pct = unit.startswith("%") or unit.startswith("percent")
    if unit in MAG and (m.group("cur") or unit not in ("k", "m", "b") or True):
        if unit in ("k", "m", "b") and not m.group("cur"):
            pass                                            # a bare trailing letter is too ambiguous to scale
        else:
            v = v.scaleb(MAG[unit])
    if m.group("sign") == "-" or (m.group("neg") and m.group("close")):
        v = -v
    return (v.normalize() if v != 0 else Decimal(0), pct)

@functools.lru_cache(maxsize=4096)
def tokens(text):
    """[(token, start_char)] for words and numbers of the normalised text."""
    t = norm(text)
    return [(m.group(0).lower(), m.start()) for m in re.finditer(r"[A-Za-z][A-Za-z']*|[$€£]?\d[\d,]*(?:\.\d+)?%?|\.\d+%?|%", t)], t

def content_words(s):
    return [w for w in re.findall(r"[a-z][a-z']{2,}", norm(s).lower()) if w not in STOP]

@functools.lru_cache(maxsize=4096)
def page_numbers(text):
    """All numeric occurrences on the page: [(canonical, token_index)]."""
    toks, t = tokens(text)
    out = []
    starts = [s for _, s in toks]
    for m in NUM_RE.finditer(t.lower()):
        if not m.group("num"):
            continue
        c = canon_number(m.group(0))
        if c is None:
            continue
        # token index nearest to the match start
        pos = m.start("num")
        lo, hi = 0, len(starts)
        while lo < hi:
            mid = (lo + hi) // 2
            if starts[mid] < pos: lo = mid + 1
            else: hi = mid
        out.append((c, lo))
        # the same digits read without the unit, so "40 percent" also offers plain 40 only when the item has no unit
    for i, (w, _) in enumerate(toks):                    # spelled-out numbers
        if w in WORDNUM:
            nxt = toks[i + 1][0] if i + 1 < len(toks) else ""
            out.append(((Decimal(WORDNUM[w]).normalize() if WORDNUM[w] else Decimal(0), nxt in ("percent", "%")), i))
    return out, toks

def sentence_ids(toks, t):
    """Sentence number for each token: a boundary is . ? ! ; followed by space, or a blank line."""
    cuts = [m.end() for m in re.finditer(r"(?<!\b[A-Z])(?<!\bU)(?<!\bv)(?<!\bNo)(?<!\bFig)(?<!\bEq)(?<!\bet al)(?<!\d)[.?!;](?=\s+[A-Z(\[\"])|\n\s*\n", t)]
    ids, ci, cur = [], 0, 0
    for _, pos in toks:
        while ci < len(cuts) and cuts[ci] <= pos:
            ci += 1; cur += 1
        ids.append(cur)
    return ids

def near(toks, idx, want, window, sids=None, numpos=None):
    """How many wanted words sit within `window` tokens of idx, in the same sentence, with no
    other number standing between the word and this number. A description on the far side of
    another figure belongs to that figure, so it cannot be borrowed."""
    if not want:
        return 0
    others = sorted(p for p in (numpos or []) if p != idx)
    left = max([p for p in others if p < idx], default=-1)
    right = min([p for p in others if p > idx], default=len(toks))
    lo, hi = max(0, idx - window, left + 1), min(len(toks), idx + window + 1, right)
    got = set()
    for j in range(lo, hi):
        if sids is not None and sids[j] != sids[idx]:
            continue
        w = toks[j][0]
        hit = next((x for x in set(want) if x == w or (len(x) >= 6 and w.startswith(x[:6]))), None)
        if hit is not None:
            got.add(hit)
    return len(got)

@functools.lru_cache(maxsize=4096)
def _sids(page_text):
    toks, t = tokens(page_text)
    return sentence_ids(toks, t)

@functools.lru_cache(maxsize=4096)
def _lines(page_text):
    """Per line: (lowercased line, numbers on it, words on it)."""
    out = []
    for line in norm(page_text).split("\n"):
        lo = line.lower()
        out.append((line, lo, frozenset(c for c, _ in page_numbers(line)[0]), frozenset(re.findall(r"[a-z][a-z\']{2,}", lo)), tuple(re.findall(r"\d+(?:\.\d+)?", lo))))
    return tuple(out)

def need(k):
    """How many context words must be found: all of them up to 2, then 60%."""
    return k if k <= 2 else math.ceil(0.6 * k)

def check(item, page_text, window=14):
    kind = item.get("kind"); value = item.get("value") or ""
    if not page_text or not page_text.strip():
        return UNRESOLVED, "no page text"
    if kind in ("equation", "table_cell"):
        # Benchmark of 2026-11-30 (bench/RESULTS.md): against text pulled from a PDF, a script
        # cannot tell which column a table value sits in. It wrongly cleared 427 of 2,210 planted
        # table errors with the best table parser. Tables and equations are therefore never
        # cleared here; they are read twice from the page image and compared (compare_items.py).
        return UNRESOLVED, "tables and equations are read twice from the page image, not cleared by script"
    if kind in ("quote", "name"):
        v = squash(value).strip(".,;:\"'")
        if len(v) < (12 if kind == "quote" else 6):
            return UNRESOLVED, "too short to clear safely"
        return (CLEARED, "exact text on page") if v in squash(page_text) else (UNRESOLVED, "exact text not found")
    if kind in ("number", "table_cell"):
        c = canon_number(value)
        if c is None:
            v = squash(value)                              # a non-numeric table cell: exact text plus labels
            if kind != "table_cell" or len(v) < 3 or v not in squash(page_text):
                return UNRESOLVED, "value not parsed or not found"
        occ, toks = page_numbers(page_text)
        if kind == "number":
            ctx = content_words(item.get("context", ""))
            if not ctx:
                return UNRESOLVED, "no context words to anchor the number"
            hits = [i for cc, i in occ if cc == c]
            if not hits:
                return UNRESOLVED, "value not on page"
            sids = _sids(page_text)
            numpos = sorted({i for cc, i in occ if cc != c})
            best = max(near(toks, i, ctx, window, sids, numpos + [h for h in hits if h != i]) for i in hits)
            return (CLEARED, "value with its context") if best >= need(len(set(ctx))) else (UNRESOLVED, "value on page but not beside its context")
        # table cell: the row label must be on the same line as the value, the column header on the page
        row, col = content_words(item.get("row", "")), content_words(item.get("col", ""))
        rownum = re.findall(r"\d+(?:\.\d+)?", norm(item.get("row", "")))
        if not row and not rownum:
            return UNRESOLVED, "no row label to anchor the cell"
        colsq = squash(item.get("col", ""))
        pagewords = set(content_words(page_text))
        if colsq and colsq not in squash(page_text) and sum(1 for w in set(col) if w in pagewords) < need(len(set(col))):
            return UNRESOLVED, "column header not on page"
        for line, lo, lnums, lw, ldig in _lines(page_text):
            if c is not None:
                if c not in lnums:
                    continue
            elif squash(value) not in squash(line):
                continue
            okw = (sum(1 for w in set(row) if w in lw) >= need(len(set(row)))) if row else True
            okn = all(n in ldig for n in rownum) if (rownum and not row) else True
            if okw and okn:
                return CLEARED, "value on the row's line, column header on page"
        return UNRESOLVED, "value not on a line with its row label"
    return UNRESOLVED, "unknown kind"
