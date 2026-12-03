#!/usr/bin/env python3
"""Compare two independent reads of the same page(s), item by item.

Usage:
    python3 compare_items.py <read A .json> <read B .json> [--out agreed.json]

Each file is a list of items, or {"items": [...]}: {"kind": number|table_cell|quote|equation|name,
"value": "...", "context": "...", "page": N (optional), "row"/"col" (table cells)}.
The two reads must be made by separate agents that never saw each other's output.

What counts as agreement (measured on 51 pages, 2026-11-30; see bench/RESULTS.md):
  - numbers and table cells: the same value (40% = 40 percent, $25K = $25,000). Row and column
    labels are NOT compared, because readers word labels differently while reading the same value.
  - equations: the same LaTeX after spacing commands are removed.
  - quotations and names: the same text, ignoring spacing.
AGREED items are accepted. Items only one reader has are DIFFER: either one reader skipped it,
or they read it differently. Those go to a third look at the page image. Exit code 1 if any differ.
Agreement is strong evidence, not proof: two readers can share a misreading.
"""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clearcheck as cc

SP = re.compile(r"\\(?:left|right|bigg?|Bigg?|quad|qquad|displaystyle|mathrm|text|operatorname|limits)(?![a-zA-Z])|\\[,;! ]")

SYN = [("\\widetilde", "\\tilde"), ("\\widehat", "\\hat"), ("\\neq", "\\ne"), ("\\leq", "\\le"), ("\\geq", "\\ge"), ("\\ldots", "\\dots"), ("\\cdots", "\\dots"),
       ("\\lvert", "|"), ("\\rvert", "|"), ("\\mid", "|"), ("\\vert", "|"), ("\\epsilon", "\\varepsilon"), ("\\dfrac", "\\frac"), ("\\tfrac", "\\frac"), ("\\to", "\\rightarrow"), ("\\ast", "*"), ("\u2212", "-")]
FONT = re.compile(r"\\(?:mathbf|boldsymbol|bm|mathrm|mathit|mathsf|text|textbf|textit|textrm|operatorname|mathnormal)(?![a-zA-Z])")

def eq_norm(v):
    """Same equation, different LaTeX spelling: fonts, spacing, braces, sizing and synonym commands are ignored.
    Symbols, digits, operators, subscripts and superscripts are all kept."""
    s = SP.sub("", v or "")
    s = FONT.sub("", s)
    for a, b in SYN: s = s.replace(a, b)
    s = re.sub(r"\\(?:tag|label)\{[^}]*\}", "", s)
    s = re.sub(r"[{}\s]", "", s)
    return s.rstrip(".,;")

def key(it):
    k = it.get("kind"); v = it.get("value") or ""; pg = it.get("page")
    if k in ("number", "table_cell"):
        c = cc.canon_number(v)
        return (pg, "value", ("n", str(c[0]), c[1]) if c else ("s", cc.squash(v)))
    if k == "equation":
        return (pg, k, eq_norm(v))
    return (pg, k, cc.squash(v).strip(".,;:\"'"))

def load(p):
    d = json.load(open(p))
    return d["items"] if isinstance(d, dict) else d

def compare(a, b):
    ka, kb = collections.defaultdict(list), collections.defaultdict(list)
    for it in a: ka[key(it)].append(it)
    for it in b: kb[key(it)].append(it)
    agreed, only_a, only_b = [], [], []
    for k in ka:
        n = min(len(ka[k]), len(kb.get(k, [])))
        agreed += ka[k][:n]; only_a += ka[k][n:]
    for k in kb:
        only_b += kb[k][min(len(kb[k]), len(ka.get(k, []))):]
    return agreed, only_a, only_b

def main():
    args = [x for i, x in enumerate(sys.argv[1:]) if not x.startswith("--") and sys.argv[i] != "--out"]
    if len(args) != 2: sys.exit(__doc__)
    agreed, only_a, only_b = compare(load(args[0]), load(args[1]))
    for tag, lst in (("ONLY IN A", only_a), ("ONLY IN B", only_b)):
        for it in lst:
            print("%s  p.%s %-10s %s%s" % (tag, it.get("page", "?"), it.get("kind"), (it.get("value") or "")[:80],
                                           ("  [row: %s | col: %s]" % (it.get("row", ""), it.get("col", ""))) if it.get("kind") == "table_cell" else ""))
    print("\n%d agreed; %d only in A; %d only in B" % (len(agreed), len(only_a), len(only_b)))
    if "--out" in sys.argv:
        json.dump(agreed, open(sys.argv[sys.argv.index("--out") + 1], "w"), indent=1)
    sys.exit(1 if only_a or only_b else 0)

if __name__ == "__main__":
    main()
