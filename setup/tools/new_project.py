#!/usr/bin/env python3
"""Create a new project folder in the vault, the same way every time.

Usage:
    python3 new_project.py "<Folder Name>" --type course|research|writing|build|personal
                           [--parent school] [--public] [--vault PATH] [--dry-run]

What it does (and nothing else):
  1. Creates <vault>/<parent>/<Folder Name>/ with the files for that type.
  2. Adds one row to the map table in <vault>/CLAUDE.md.
  3. Adds the folder to the matching path rule in <vault>/.claude/rules/:
       course   -> course-work.md      research -> cited-work.md
       personal -> personal.md         --public -> public-output.md
It refuses to overwrite an existing folder. --dry-run prints the plan and writes nothing.
The same inputs always produce the same files: there is no model in this script.

Types:
  course    a class: sources/, _extracted/, index.md, known-issues.md, STATUS.md
  research  cited work (paper, thesis, brief): literature/, sources/, _extracted/, verification/, STATUS.md
  writing   essays and drafts that are not cited research: drafts/, STATUS.md
  build     code or a site: STATUS.md only (add a git repo yourself)
  personal  private notes: nothing but a README; marked private
"""
import datetime, os, re, sys

_UP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# the vault this script sits in (<vault>/_meta/tools/), else the original location
VAULT_DEFAULT = _UP if os.path.exists(os.path.join(_UP, "CLAUDE.md")) else os.path.expanduser("~/Documents/Knowledge")

CLAUDE = {
"course": """# {name}: session conventions

Course folder. State lives in `STATUS.md`; read it first.

- Sources are the truth. Files in `sources/` are never edited. Text in `_extracted/` is machine output: regenerate it with `_meta/tools/extract.py`, never hand-edit.
- `index.md` says what is on which page. Cite by source ID and page, never by memory.
- `known-issues.md` lists typos and traps found in the sources. Add to it whenever one is found.
- Teaching: I attempt before I see an answer. One algebra or calculus move per line, with the reason. The professor's notation.
- Anything built from the sources (a study block, a solution, a summary) is checked by the `verifier` agent with the `verify-textbook` profile before it is used. Numbers are recomputed by a script, not approved by eye.
- One item per agent. Briefs name this folder's `index.md` and `known-issues.md`.
""",
"research": """# {name}: ground rules

Cited work. State lives in `STATUS.md`; read it first.

GROUND TRUTH
1. Source documents are the truth. If it is not in a source, it does not exist.
2. A markdown note is a claim to be verified against its source.

RULES
- Never infer, interpolate or assume. No support located on a page means NOT VERIFIED.
- Never cite from memory. Every number, quote and attribution carries file and page.
- Each citation is independent. Earlier verified ones say nothing about the next.
- Do not compute interactively. Write a script, run it, keep it in `verification/`.

PIPELINE (one segment per agent)
1. `python3 _meta/tools/extract.py <source> <this folder>/_extracted/<slug>`
2. `source-reader` writes the note into `literature/`.
3. `python3 _meta/tools/cite_check.py <note> <ingest folder>/pages` must pass (it refuses a source without two reads of every chunk).
4. `verifier` checks the note; the main thread applies its exact replacements.
5. The main thread spot-checks against the source before the note is used.
""",
"writing": """# {name}: conventions

Writing that is not cited research. State lives in `STATUS.md`.

- Plain prose. Short declarative sentences. Do not restate what is already established.
- Drafts go in `drafts/`, one file per version, never overwritten.
- If a draft starts citing sources or quoting numbers, it has become research: run
  `python3 _meta/tools/new_project.py` with `--type research` and move it there.
""",
"build": """# {name}: conventions

A build project (code or a site). State lives in `STATUS.md`.

- A claim that something works needs the observed signal, not a passing unit test alone.
- Write a script rather than computing or fixing things by hand, so the result is repeatable.
- Never push or deploy without an explicit yes in the conversation.
""",
"personal": """# {name}

Private. Nothing here is copied, quoted or summarised into a public folder or sent anywhere.
""",
}

STATUS = """# {name}: status

Created {date}. This file is the handoff between sessions: update it at the end of each one.
Agent briefs point here, because agents do not see the conversation.

## Now

- (what is in progress)

## Next

- (the next concrete step)

## Decisions

| Date | Decision | Why |
|---|---|---|

## Open questions

-
"""

FILES = {
    "course":   {"dirs": ["sources", "_extracted"], "files": {"index.md": "# {name}: source index\n\nOne section per source file: its ID, page count, and what is on which page. Built one chapter per agent; records where things are, not what they say.\n", "known-issues.md": "# {name}: known issues in the sources\n\n| Source and page | Printed | Correct | Found on |\n|---|---|---|---|\n"}},
    "research": {"dirs": ["literature", "sources", "_extracted", "verification"], "files": {"NOT-VERIFIED-register.md": "# {name}: claims not yet verified\n\n| Claim | Where it is used | What would verify it | Opened |\n|---|---|---|---|\n"}},
    "writing":  {"dirs": ["drafts"], "files": {}},
    "build":    {"dirs": [], "files": {}},
    "personal": {"dirs": [], "files": {}},
}
RULE = {"course": "course-work.md", "research": "cited-work.md", "personal": "personal.md"}
MAP_NOTE = {"course": "Course material", "research": "Cited work: sources, notes, verification", "writing": "Drafts", "build": "Build project", "personal": "Private"}

def add_rule_path(vault, rule, rel, dry):
    p = os.path.join(vault, ".claude", "rules", rule)
    if not os.path.exists(p):
        return "rule file missing, skipped: " + rule
    s = open(p).read()
    line = '  - "%s/**"\n' % rel
    if line in s:
        return "already in " + rule
    m = re.search(r"^paths:\n((?:  - .*\n)+)", s, re.M)
    if not m:
        return "no paths: block in %s, skipped" % rule
    s2 = s[: m.end(1)] + line + s[m.end(1):]
    if not dry: open(p, "w").write(s2)
    return "added to " + rule

def add_map_row(vault, rel, name, kind, dry):
    p = os.path.join(vault, "CLAUDE.md")
    if not os.path.exists(p):
        return "no root CLAUDE.md, skipped"
    s = open(p).read()
    row = "| `%s/` | %s. State: `STATUS.md` | its CLAUDE.md |\n" % (rel, MAP_NOTE[kind])
    if "`%s/`" % rel in s:
        return "already in the map"
    rows = list(re.finditer(r"^\|.*\|\n", s, re.M))
    hdr = s.find("## Map")
    table = [m for m in rows if m.start() > hdr] if hdr >= 0 else []
    if not table:
        return "no map table found, skipped"
    # insert after the last contiguous row of the first table under "## Map"
    last = table[0]
    for m in table[1:]:
        if m.start() == last.end(): last = m
        else: break
    s2 = s[: last.end()] + row + s[last.end():]
    if not dry: open(p, "w").write(s2)
    return "row added to the root map"

def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("--") or "--type" not in a: sys.exit(__doc__)
    name = a[0].strip().strip("/")
    kind = a[a.index("--type") + 1]
    if kind not in CLAUDE: sys.exit("unknown type %r. Use: %s" % (kind, ", ".join(CLAUDE)))
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._&()-]{0,79}", name): sys.exit("folder name must be plain letters, digits, spaces and . _ & ( ) -")
    vault = os.path.abspath(a[a.index("--vault") + 1]) if "--vault" in a else VAULT_DEFAULT
    parent = a[a.index("--parent") + 1].strip("/") if "--parent" in a else ("school" if kind == "course" else ("personal" if kind == "personal" else ""))
    dry, public = "--dry-run" in a, "--public" in a
    if public and kind == "personal": sys.exit("a personal folder cannot be --public")
    rel = (parent + "/" if parent else "") + name
    dest = os.path.join(vault, rel)
    if os.path.exists(dest): sys.exit("refusing: %s already exists" % dest)
    date = datetime.date.today().isoformat()
    plan = [("dir", dest)] + [("dir", os.path.join(dest, d)) for d in FILES[kind]["dirs"]]
    plan += [("file", os.path.join(dest, "CLAUDE.md" if kind != "personal" else "README.md"), CLAUDE[kind].format(name=name))]
    if kind != "personal":
        plan += [("file", os.path.join(dest, "STATUS.md"), STATUS.format(name=name, date=date))]
    plan += [("file", os.path.join(dest, f), body.format(name=name)) for f, body in FILES[kind]["files"].items()]
    for item in plan:
        print(("would create " if dry else "create ") + item[0] + "  " + os.path.relpath(item[1], vault))
        if dry: continue
        if item[0] == "dir": os.makedirs(item[1], exist_ok=True)
        else:
            with open(item[1], "w") as f: f.write(item[2])
    for d in FILES[kind]["dirs"]:
        if not dry: open(os.path.join(dest, d, ".gitkeep"), "w").close()
    notes = [add_map_row(vault, rel, name, kind, dry)]
    if kind in RULE: notes.append(add_rule_path(vault, RULE[kind], rel, dry))
    if public: notes.append(add_rule_path(vault, "public-output.md", rel, dry))
    for n in notes: print(("would: " if dry else "done: ") + n)
    print("\nNext: open a session in %s and fill in STATUS.md." % rel if kind != "personal" else "")

if __name__ == "__main__":
    main()
