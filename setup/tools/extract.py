#!/usr/bin/env python3
"""Extract a source document to plain text by machine, one file per page where the
format has pages. No model is involved. Pages whose text looks wrong are listed for
the next rung (OCR, then a model reading the page image) instead of being trusted.

Usage:
    python3 extract.py <source file> <output dir> [--images] [--handwritten]

Rungs:
    PDF with text layer        -> pdftotext -layout, per page
    PDF page failing the check -> OCR with tesseract if installed, else listed
    docx / epub / html / odt   -> pandoc -t plain (one file; no page numbers)
    txt / md                   -> copied
    handwriting (--handwritten)-> no OCR; pages rendered and queued for two model reads
    anything else              -> reported as unsupported, nothing written

Output dir gets: page-0001.txt ..., manifest.json, NEEDS-REVIEW.txt (if any page
failed the check). --images also renders failing pages to PNG for a model read.
Never edit the output by hand. Regenerate.
"""
import json, os, re, shutil, subprocess, sys

def tool(name):
    for d in ("/opt/homebrew/bin", "/opt/anaconda3/bin", "/usr/local/bin", "/usr/bin"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return shutil.which(name)

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace")

_DICT = None
def dictionary():
    """System word list, if present. Used only to catch scrambled letters."""
    global _DICT
    if _DICT is None:
        _DICT = set()
        p = "/usr/share/dict/words"
        if os.path.exists(p):
            with open(p, errors="replace") as f:
                _DICT = {w.strip().lower() for w in f if len(w) > 3}
    return _DICT

def check(text):
    """LIMIT: this is a legibility test, not a correctness test. Text with real words in
    the wrong order, or fluent text from the wrong page, passes. Only a second independent
    read (compare_reads.py) or a check against the cited claim catches those."""
    t = text.strip()
    if len(t) < 40:
        return False, "almost no text (%d chars): scan, image or blank page" % len(t)
    letters = sum(c.isalnum() or c.isspace() for c in t)
    if letters / len(t) < 0.70:
        return False, "%.0f%% of characters are symbols: garbled text layer or dense math" % (100 * (1 - letters / len(t)))
    words = re.findall(r"[A-Za-z]{2,}", t)
    if len(words) < 8:
        return False, "fewer than 8 words"
    if "�" in t or t.count("(cid:") > 3:
        return False, "undecodable glyphs in the text layer"
    longw = [w.lower() for w in words if len(w) >= 4]
    if longw:
        doubled = sum(1 for w in longw if len(w) % 2 == 0 and all(w[i] == w[i + 1] for i in range(0, len(w), 2)))
        if doubled / len(longw) > 0.25:
            return False, "doubled glyphs (e.g. 'PPrroobb'): broken text layer"
        novowel = sum(1 for w in longw if not re.search(r"[aeiouy]", w))
        if novowel / len(longw) > 0.30:
            return False, "%.0f%% of words have no vowel: scrambled or mis-encoded text" % (100 * novowel / len(longw))
    known = dictionary()
    if known and len(longw) >= 12:
        five = [w for w in longw if len(w) >= 5]
        if five:
            hit = sum(1 for w in five if w in known or w.rstrip("s") in known or w[:-2] in known or w[:-3] in known)
            if hit / len(five) < 0.45:
                return False, "only %.0f%% of longer words are dictionary words: letters scrambled or wrong encoding" % (100 * hit / len(five))
    if len(words) >= 40:
        common = {"the", "of", "and", "a", "to", "in", "is", "that", "for", "with", "as", "are", "be", "by", "on", "we", "or", "if", "an", "at"}
        if len(common & {w.lower() for w in re.findall(r"[A-Za-z]+", t)}) < 3:
            return False, "40+ words but almost no common English words: scrambled word order or wrong encoding"
    return True, ""

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    src, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    images = "--images" in sys.argv
    handwritten = "--handwritten" in sys.argv
    if not os.path.isfile(src):
        sys.exit("not a file: " + src)
    os.makedirs(out, exist_ok=True)
    ext = os.path.splitext(src)[1].lower()
    manifest = {"source": src, "format": ext, "pages": [], "method": None}
    review = []
    model_queue = []

    if ext == ".pdf":
        pdftotext, pdfinfo, pdftoppm, tess = tool("pdftotext"), tool("pdfinfo"), tool("pdftoppm"), tool("tesseract")
        if not pdftotext or not pdfinfo:
            sys.exit("pdftotext / pdfinfo not found (poppler)")
        m = re.search(r"Pages:\s+(\d+)", run([pdfinfo, src]).stdout)
        if not m:
            sys.exit("could not read page count")
        n = int(m.group(1))
        manifest["method"] = "pdftotext -layout, per page"
        for i in range(1, n + 1):
            text = run([pdftotext, "-layout", "-f", str(i), "-l", str(i), src, "-"]).stdout
            ok, why = check(text)
            how = "pdftotext"
            if handwritten:
                # Handwriting: OCR is unreliable, so do not try it. Render the page and
                # queue it for two independent model reads (see compare_reads.py).
                ok, why, how = False, "handwritten: needs two independent model reads", "none (queued for model read)"
                if pdftoppm:
                    run([pdftoppm, "-r", "200", "-png", "-f", str(i), "-l", str(i), "-singlefile", src, os.path.join(out, "page-%04d" % i)])
                model_queue.append(i)
            elif not ok and (tess or images) and pdftoppm:
                png = os.path.join(out, "page-%04d" % i)
                run([pdftoppm, "-r", "200", "-png", "-f", str(i), "-l", str(i), "-singlefile", src, png])
                if tess:
                    ocr = run([tess, png + ".png", "-", "--psm", "6"]).stdout
                    ok2, why2 = check(ocr)
                    if ok2:
                        text, ok, how, why = ocr, True, "tesseract OCR (unverified: compare with a model read)", ""
                    else:
                        why += "; OCR also failed: " + why2
                        model_queue.append(i)
                else:
                    model_queue.append(i)
            with open(os.path.join(out, "page-%04d.txt" % i), "w") as f:
                f.write(text)
            manifest["pages"].append({"page": i, "chars": len(text.strip()), "method": how, "ok": ok, "reason": why})
            if not ok or how.startswith("tesseract"):
                review.append("page %d: %s" % (i, why or how))
    elif ext in (".docx", ".epub", ".html", ".htm", ".odt", ".rtf"):
        pandoc = tool("pandoc")
        if not pandoc:
            sys.exit("pandoc not found")
        r = run([pandoc, src, "-t", "plain", "--wrap=none"])
        if r.returncode != 0:
            sys.exit("pandoc failed: " + r.stderr[:300])
        with open(os.path.join(out, "document.txt"), "w") as f:
            f.write(r.stdout)
        ok, why = check(r.stdout)
        manifest["method"] = "pandoc -t plain (no page numbers: cite by section heading)"
        manifest["pages"].append({"page": None, "chars": len(r.stdout), "method": "pandoc", "ok": ok, "reason": why})
        if not ok:
            review.append("document: " + why)
    elif ext in (".txt", ".md"):
        shutil.copyfile(src, os.path.join(out, "document.txt"))
        manifest["method"] = "copied"
    else:
        sys.exit("unsupported format %s: convert to PDF first, or read page images with a model and say so" % ext)

    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    rp = os.path.join(out, "NEEDS-REVIEW.txt")
    if review:
        with open(rp, "w") as f:
            f.write("These pages were NOT reliably extracted. Do not cite them from this text.\n"
                    "Next rung: OCR (if not already tried), then a model reading the page image,\n"
                    "with the two compared by script and disagreements sent to the verifier.\n\n" + "\n".join(review) + "\n")
    elif os.path.exists(rp):
        os.remove(rp)
    mq = os.path.join(out, "NEEDS-MODEL-READ.txt")
    if model_queue:
        with open(mq, "w") as f:
            f.write("Pages no machine method could read. Each needs TWO independent model reads of its\n"
                    "page image (page-NNNN.png here), saved as read-a/page-NNNN.txt and read-b/page-NNNN.txt,\n"
                    "then: python3 compare_reads.py read-a read-b. Agreeing pages are accepted; differing\n"
                    "lines go to the verifier with the image.\n\n" + "\n".join("page %d" % i for i in model_queue) + "\n")
    elif os.path.exists(mq):
        os.remove(mq)
    total = len(manifest["pages"])
    print("%s: %d unit(s) written to %s; %d need review%s" % (
        os.path.basename(src), total, out, len(review),
        "" if tool("tesseract") or ext != ".pdf" else " (tesseract not installed: OCR rung skipped)"))

if __name__ == "__main__":
    main()
