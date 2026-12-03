#!/usr/bin/env python3
"""Rank a source by rule, not by impression.

    source_check.py "10.1093/qje/qjz015"                      a DOI
    source_check.py --title "Food Deserts and the Causes of Nutritional Inequality"
    source_check.py --cite "Chevron U. S. A. Inc. v. NRDC, 467 U. S. 837 (1984)"     a legal citation
    source_check.py --list sources.txt [--json]               one DOI, title or legal citation per line

Labels for papers and books (from OpenAlex, an open scholarly index; no account needed):
  FOUNDATIONAL   in the top 10% of citations for its subfield, publication type and year
  RANKED n%      found, with its field-and-year percentile
  RECENT         published in the last 2 years: percentile not yet stable, shown but not relied on
  UNRANKED       not found, or found without a percentile. Never treated as foundational.
Labels for legal sources (from the citation's form alone; citations are not counted):
  PRIMARY: CONSTITUTION / STATUTE / REGULATION / US SUPREME COURT / FEDERAL APPEALS / FEDERAL DISTRICT / STATE COURT
  SECONDARY: LAW REVIEW / TREATISE OR RESTATEMENT
  Whether a case is binding depends on the court you are in, and whether it is still good law
  is NOT checked here. Both are marked for a person.

A title must match exactly (ignoring case, spacing and punctuation) or the source is UNRANKED with
the closest title shown. The rule and the window come from citation-policy.json when one is found
in the current folder or given with --policy. What is sent out: the DOI or title only.
"""
import datetime, json, os, re, sys, urllib.parse, urllib.request

API = "https://api.openalex.org/works"
FIELDS = "id,doi,title,publication_year,type,cited_by_count,fwci,citation_normalized_percentile,primary_topic"

def squash(t):
    return re.sub(r"[^a-z0-9]+", "", (t or "").lower())

_last = [0.0]
def fetch(url):
    """One request a second, three tries. The index rate-limits anonymous use; setting the environment
    variable OPENALEX_MAILTO to an address you choose puts requests in its faster queue (optional)."""
    import time
    mail = os.environ.get("OPENALEX_MAILTO")
    if mail: url += ("&" if "?" in url else "?") + "mailto=" + urllib.parse.quote(mail)
    err = None
    for wait in (0, 3, 8):
        time.sleep(max(wait, 1.1 - (time.time() - _last[0])) if (wait or _last[0]) else 0)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "source-check-script"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8")), None
        except Exception as e:
            err = repr(e)[:120]
            if "404" in err: return None, None          # a DOI the index does not have: not found, not a failure
            if "429" not in err and "timed out" not in err and "50" not in err: break
    return None, err

def classify(work, policy=None, year_now=None):
    """Pure function: an OpenAlex work record -> (label, detail). Used by the self-test with canned records."""
    policy = policy or {}; year_now = year_now or datetime.date.today().year
    recent = int((policy.get("foundational") or {}).get("recent_years", 2))
    if not work:
        return "UNRANKED", "not found"
    yr = work.get("publication_year"); pct = (work.get("citation_normalized_percentile") or {})
    topic = work.get("primary_topic") or {}; sub = (topic.get("subfield") or {}).get("display_name") or "unknown subfield"
    base = "%s, %s citations, %s" % (yr, work.get("cited_by_count"), sub)
    val = pct.get("value")
    if yr and year_now - int(yr) < recent:
        return "RECENT", base + (", percentile %.0f (not yet stable)" % (100 * val) if isinstance(val, (int, float)) else "")
    if not isinstance(val, (int, float)):
        return "UNRANKED", base + ", no percentile in the index"
    if pct.get("is_in_top_10_percent") is True:
        return "FOUNDATIONAL", base + ", percentile %.1f for its subfield, type and year" % (100 * val)
    return "RANKED %.0f%%" % (100 * val), base

LEGAL = [
    (r"\bU\.?\s?S\.?\s?Const\b|\bamend\.\s", "PRIMARY: CONSTITUTION"),
    (r"\b\d+\s+U\.?\s?S\.?\s?C\.?(\s?A\.?)?\s*§|\bStat\.\s+\d+|\bPub\.\s?L\.", "PRIMARY: STATUTE"),
    (r"\b\d+\s+C\.?\s?F\.?\s?R\.?\s*(§|pt\.|part)|\bFed\.\s?Reg\.", "PRIMARY: REGULATION"),
    (r"\b\d+\s+U\.\s?S\.\s+(\d+|_+)|\b\d+\s+S\.\s?Ct\.\s+\d+|\bL\.\s?Ed\.", "PRIMARY: US SUPREME COURT"),
    (r"\b\d+\s+F\.\s?(2d|3d|4th)\s+\d+|\bF\.\s?App'?x\b", "PRIMARY: FEDERAL APPEALS"),
    (r"\b\d+\s+F\.\s?Supp\.(\s?(2d|3d))?\s+\d+|\bB\.R\.\s+\d+", "PRIMARY: FEDERAL DISTRICT"),
    (r"\b\d+\s+(N\.Y\.|Cal\.|Tex\.|Ill\.|Mass\.|Pa\.|Ohio|Fla\.|N\.J\.|Wash\.|A\.|P\.|N\.E\.|N\.W\.|S\.E\.|S\.W\.|So\.)\s?(2d|3d|4th|5th)?\s+\d+", "PRIMARY: STATE COURT"),
    (r"\bL\.\s?Rev\.|\bL\.\s?J\.|\bLaw\s+Review\b|\bJ\.\s?L\.\s|\bS\.\s?Ct\.\s?Rev\.", "SECONDARY: LAW REVIEW"),
    (r"\bRestatement\b|\bTreatise\b|\bWright\s*&\s*Miller\b|\bCorbin on\b|\bWilliston on\b", "SECONDARY: TREATISE OR RESTATEMENT"),
]

def legal_tier(cite):
    for pat, lab in LEGAL:
        if re.search(pat, cite, re.I if lab.startswith("SECONDARY") or "CONSTITUTION" in lab else 0):
            m = re.search(r"\((?:[^()]*?\s)?((?:1[6-9]|20)\d\d)\)", cite)
            return lab, ("decided or published %s; " % m.group(1) if m else "") + "binding or persuasive depends on your court, and whether it is still good law is NOT VERIFIED"
    return None, None

def looks_legal(s):
    return bool(re.search(r"\sv\.\s|§|\bU\.\s?S\.\s+\d|\bF\.\s?(2d|3d|4th|Supp)|\bC\.?F\.?R|\bL\.\s?Rev\.|\bL\.\s?J\.|\bS\.\s?Ct\.\s?Rev\.|\bRestatement\b|Const\.", s))

def check_one(s, policy=None, force=None):
    s = s.strip()
    kind = force or ("doi" if re.match(r"^(https?://(dx\.)?doi\.org/)?10\.\d{4,9}/\S+$", s) else ("cite" if looks_legal(s) else "title"))
    if kind == "cite":
        lab, det = legal_tier(s)
        return {"input": s, "label": lab or "UNRANKED", "detail": det or "citation form not recognised", "kind": "legal"}
    if kind == "doi":
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", s)
        w, err = fetch("%s/https://doi.org/%s?select=%s" % (API, urllib.parse.quote(doi, safe="/"), FIELDS))
        if err: return {"input": s, "label": "UNRANKED", "detail": "lookup failed (%s): NOT VERIFIED, try again or check by hand" % err, "kind": "paper"}
        lab, det = classify(w, policy)
        return {"input": s, "label": lab, "detail": det, "title": (w or {}).get("title"), "kind": "paper"}
    w, err = fetch("%s?filter=title.search:%s&per-page=8&select=%s" % (API, urllib.parse.quote('"%s"' % s.replace('"', "")), FIELDS))
    res = (w or {}).get("results") or []
    exact = [r for r in res if squash(r.get("title")) == squash(s)]
    if err or not exact:
        # second route: find the DOI by exact title in Crossref (the DOI registry), then rank that DOI
        cw, cerr = fetch("https://api.crossref.org/works?rows=5&select=DOI,title&query.title=%s" % urllib.parse.quote(s))
        hits = [i for i in ((cw or {}).get("message") or {}).get("items", []) if any(squash(t) == squash(s) for t in (i.get("title") or []))]
        for h in hits[:3]:
            w2, e2 = fetch("%s/https://doi.org/%s?select=%s" % (API, urllib.parse.quote(h["DOI"], safe="/"), FIELDS))
            if w2: exact.append(w2)
        if not exact and (err or cerr):
            return {"input": s, "label": "UNRANKED", "detail": "lookup failed (%s): NOT VERIFIED, try again later or give the DOI" % (err or cerr), "kind": "paper"}
    if not exact:
        return {"input": s, "label": "UNRANKED", "detail": "no exact title match in the index" + ("; closest: \"%s\" (%s)" % (res[0].get("title"), res[0].get("publication_year")) if res else ""), "kind": "paper"}
    ranked = [r for r in exact if isinstance((r.get("citation_normalized_percentile") or {}).get("value"), (int, float))]
    best = max(ranked or exact, key=lambda r: r.get("cited_by_count") or 0)        # prefer the record the index has ranked
    lab, det = classify(best, policy)
    return {"input": s, "label": lab, "detail": det + ("; %d records share this title, most-cited used" % len(exact) if len(exact) > 1 else ""), "title": best.get("title"), "doi": best.get("doi"), "kind": "paper"}

def load_policy():
    p = sys.argv[sys.argv.index("--policy") + 1] if "--policy" in sys.argv else next((x for x in ("citation-policy.json", os.path.join(os.path.dirname(os.path.abspath(__file__)), "profiles", "citation-policy.default.json")) if os.path.exists(x)), None)
    return json.load(open(p)) if p else {}

def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    policy = load_policy(); items = []
    if "--list" in a:
        items = [(l.strip(), None) for l in open(a[a.index("--list") + 1]) if l.strip() and not l.startswith("#")]
    elif "--title" in a: items = [(a[a.index("--title") + 1], "title")]
    elif "--cite" in a: items = [(a[a.index("--cite") + 1], "cite")]
    else: items = [(a[0], None)]
    out = [check_one(s, policy, f) for s, f in items]
    if "--json" in a: print(json.dumps(out, indent=1, ensure_ascii=False)); return
    for r in out:
        print("%-28s %s" % (r["label"], r["input"][:90])); print("%-28s %s" % ("", r["detail"]))

if __name__ == "__main__":
    main()
