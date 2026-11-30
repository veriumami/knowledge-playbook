#!/usr/bin/env python3
"""Compare two independent reads of the same pages (OCR vs model, or model vs model).

Usage:
    python3 compare_reads.py <dir A> <dir B> [--threshold 0.97]

Each dir holds page-NNNN.txt files. A page is ACCEPTED only if
  (1) every number in A appears in B the same number of times, and
  (2) the word-level similarity is at or above the threshold.
Numbers are compared exactly, because one changed digit is the error that matters
most and a similarity score hides it. Exit code 1 if any page differs or is missing.
This script decides agreement, not truth: two reads can agree and both be wrong,
so accepted pages are still spot-checked against the image.
"""
import collections, difflib, os, re, sys

NUM = re.compile(r"-?\d+(?:[.,]\d+)*(?:/\d+)?")

def norm(t):
    t = t.replace("−", "-").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", t).strip().lower()

def words(t):
    return re.findall(r"[a-z]+|\d+(?:[.,]\d+)*|[^\sa-z\d]", t)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    thr = 0.97
    if "--threshold" in sys.argv:
        thr = float(sys.argv[sys.argv.index("--threshold") + 1])
    a_dir, b_dir = args
    pages = sorted(set(f for d in (a_dir, b_dir) for f in os.listdir(d) if re.fullmatch(r"page-\d+\.txt", f)))
    if not pages:
        sys.exit("no page-NNNN.txt files found")
    bad = 0
    for f in pages:
        pa, pb = os.path.join(a_dir, f), os.path.join(b_dir, f)
        if not (os.path.exists(pa) and os.path.exists(pb)):
            print("%s  MISSING in %s" % (f, a_dir if not os.path.exists(pa) else b_dir)); bad += 1; continue
        ta, tb = norm(open(pa, errors="replace").read()), norm(open(pb, errors="replace").read())
        na, nb = collections.Counter(NUM.findall(ta)), collections.Counter(NUM.findall(tb))
        only_a, only_b = na - nb, nb - na
        wa, wb = words(ta), words(tb)
        ratio = difflib.SequenceMatcher(None, wa, wb, autojunk=False).ratio()
        if only_a or only_b or ratio < thr:
            bad += 1
            print("%s  DIFFER  similarity %.3f" % (f, ratio))
            if only_a or only_b:
                print("    numbers only in A: %s" % dict(only_a))
                print("    numbers only in B: %s" % dict(only_b))
            sm = difflib.SequenceMatcher(None, wa, wb, autojunk=False)
            shown = 0
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag != "equal" and shown < 8:
                    print("    A: %-40s | B: %s" % (" ".join(wa[i1:i2])[:40], " ".join(wb[j1:j2])[:40])); shown += 1
        else:
            print("%s  AGREE   similarity %.3f, %d numbers match" % (f, ratio, sum(na.values())))
    print("\n%d of %d pages agree; %d need the verifier with the page image" % (len(pages) - bad, len(pages), bad))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
