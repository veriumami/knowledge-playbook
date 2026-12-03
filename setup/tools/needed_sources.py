#!/usr/bin/env python3
"""The list of sources a project needs but does not have: what to get, where, and why.

    needed_sources.py add <project dir> --title "..." [--authors "..."] [--year N] [--doi 10....] [--cite "legal citation"]
                          --claim "what in the project needs it" [--where "journal site, library, database"]
                          [--tried "what failed: e.g. WebFetch 403, Chrome paywall"] [--url https://...]
    needed_sources.py got <project dir> <number> [--file path/to/the/file]      mark one as obtained
    needed_sources.py list <project dir>

Writes <project>/needed-sources.json (the record) and <project>/NEEDED-SOURCES.md (the page you read).
Each entry is ranked by source_check.py when added, so an obscure paper arrives labelled as one.
A source goes on this list only after the access ladder is exhausted: direct fetch, then the
logged-in browser, then here. Nothing on the list may be cited or summarised until it is obtained:
a claim that depends on it is NOT VERIFIED.
"""
import datetime, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import source_check as sc

def opt(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default

def paths(proj):
    proj = os.path.abspath(proj)
    if not os.path.isdir(proj): sys.exit("not a folder: " + proj)
    return os.path.join(proj, "needed-sources.json"), os.path.join(proj, "NEEDED-SOURCES.md")

def render(rec, md):
    need = [r for r in rec if not r.get("obtained")]; have = [r for r in rec if r.get("obtained")]
    L = ["# Sources to get", "", "Made by `needed_sources.py`. Do not edit: use the script. %d to get, %d obtained." % (len(need), len(have)), "",
         "Nothing on the \"to get\" list may be cited or summarised. A claim that depends on one of these is NOT VERIFIED until the file is in the project.", ""]
    if need:
        L += ["## To get", "", "| # | Source | Rank | Needed for | Where to get it | What was tried |", "|---|---|---|---|---|---|"]
        for r in need:
            src = "%s%s%s" % (r["title"], (", " + r["authors"]) if r.get("authors") else "", (" (%s)" % r["year"]) if r.get("year") else "")
            ident = r.get("doi") and ("doi:" + r["doi"]) or r.get("cite") or r.get("url") or ""
            L.append("| %d | %s%s | %s | %s | %s | %s |" % (r["n"], src.replace("|", "/"), ("<br>" + ident) if ident else "", r.get("rank", "UNRANKED"), (r.get("claim") or "").replace("|", "/"),
                                                      (r.get("where") or "not stated").replace("|", "/"), (r.get("tried") or "").replace("|", "/")))
        L.append("")
    if have:
        L += ["## Obtained", "", "| # | Source | File | Date |", "|---|---|---|---|"]
        for r in have: L.append("| %d | %s | %s | %s |" % (r["n"], r["title"].replace("|", "/"), r.get("file") or "", r.get("obtained")))
        L.append("")
    open(md, "w").write("\n".join(L))

def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("add", "got", "list"): sys.exit(__doc__)
    js, md = paths(sys.argv[2]); rec = json.load(open(js)) if os.path.exists(js) else []
    if sys.argv[1] == "add":
        title, claim = opt("--title"), opt("--claim")
        if not title or not claim: sys.exit("--title and --claim are both required: say exactly what to get and what needs it")
        key = sc.squash(title)
        if any(sc.squash(r["title"]) == key and not r.get("obtained") for r in rec): sys.exit("already on the list: " + title)
        r = {"n": max([x["n"] for x in rec], default=0) + 1, "title": title, "authors": opt("--authors"), "year": opt("--year"), "doi": opt("--doi"), "cite": opt("--cite"),
             "url": opt("--url"), "claim": claim, "where": opt("--where"), "tried": opt("--tried"), "added": datetime.date.today().isoformat()}
        if "--no-rank" in sys.argv: r["rank"] = "UNRANKED (not looked up)"
        else:
            res = sc.check_one(r["doi"] or r["cite"] or title, sc.load_policy(), "doi" if r["doi"] else ("cite" if r["cite"] else None))
            r["rank"] = res["label"]; r["rank_detail"] = res["detail"]
        rec.append(r); print("added #%d  [%s]  %s" % (r["n"], r["rank"], title))
    elif sys.argv[1] == "got":
        n = int(sys.argv[3]); r = next((x for x in rec if x["n"] == n), None)
        if not r: sys.exit("no entry #%d" % n)
        f = opt("--file")
        if f and not os.path.exists(f): sys.exit("file not found: " + f)
        r["obtained"] = datetime.date.today().isoformat(); r["file"] = f; print("marked #%d obtained" % n)
    json.dump(rec, open(js, "w"), indent=1, ensure_ascii=False); render(rec, md)
    if sys.argv[1] == "list": print(open(md).read())
    else: print(md)

if __name__ == "__main__":
    main()
