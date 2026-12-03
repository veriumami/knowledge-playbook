#!/usr/bin/env python3
"""Set up a vault from the answers the wizard saved. No model in this script: same profile, same vault.

    setup.py check [--profile vault-profile.json]     which programs are installed, what each one is for
    setup.py inventory [--profile vault-profile.json] what Claude already loads on this machine, and what you could switch off
    setup.py build <folder> --profile vault-profile.json [--dry-run]

The profile is the file wizard.html downloads. `build` refuses a profile with anything it does not
recognise, so a vague or mistyped answer stops here instead of becoming a wrong folder.
Nothing is written outside <folder>. Nothing is installed that the profile does not name.
"""
import json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
LEARNING = ["worked-examples", "questions", "recall", "none"]
TYPES = ["course", "research", "writing", "build", "personal"]
SOURCES = ["pdf", "scan", "handwriting", "office", "web"]
VAGUE = {"stuff", "misc", "things", "work", "school", "notes", "project", "class", "test", "untitled", "other", "general"}
# program, what it is for, which source kinds need it, how to get it (macOS)
TOOLS = [("python3", "runs every script in the kit", None, "already here if you can read this"),
         ("pdftotext", "reads the text of PDFs (part of poppler)", ["pdf", "scan", "handwriting"], "brew install poppler"),
         ("pdftoppm", "turns PDF pages into images for the two reads (part of poppler)", ["pdf", "scan", "handwriting"], "brew install poppler"),
         ("tesseract", "finds headings on scanned pages; scans still get two reads by Claude", ["scan", "handwriting"], "brew install tesseract"),
         ("pandoc", "reads Word and similar files", ["office"], "brew install pandoc"),
         ("gh", "fetches a catalog skill at its pinned commit; only needed if you ticked one that is not part of this kit", "skills", "brew install gh, then: gh auth login"),
         ("git", "optional: version history for your vault", None, "xcode-select --install"),
         ("claude", "Claude Code itself", None, "https://code.claude.com/docs/en/setup")]

def catalog(): return json.load(open(os.path.join(HERE, "catalog.json")))

def validate(p):
    """Every problem with a profile, as plain sentences. Empty list = usable."""
    E = []; cat = catalog(); roles = {r["id"]: r for r in cat["roles"]}
    known = {"version", "owner", "role", "learning", "sources", "projects", "skills"}
    for k in p:
        if k not in known: E.append("unknown entry %r (the wizard writes only: %s)" % (k, ", ".join(sorted(known))))
    if p.get("version") != 1: E.append("version must be 1")
    if p.get("role") not in roles: E.append("role must be one of: " + ", ".join(roles))
    if p.get("learning") not in LEARNING: E.append("learning must be one of: " + ", ".join(LEARNING))
    for s in p.get("sources") or []:
        if s not in SOURCES: E.append("source kind %r is not one of: %s" % (s, ", ".join(SOURCES)))
    if len(p.get("owner") or "") > 60: E.append("owner label is longer than 60 characters")
    seen = set()
    if not p.get("projects"): E.append("no projects: name at least one class, paper or piece of work you are doing now")
    for q in p.get("projects") or []:
        n = (q.get("name") or "").strip()
        if len(n) < 3 or n.lower() in VAGUE: E.append("project name %r is too vague: use the real name, such as \"Constitutional Law\" or \"Thesis on rent control\"" % n)
        if re.search(r'[/\\:*?"<>|]', n): E.append("project name %r has a character a folder name cannot hold" % n)
        if q.get("type") not in TYPES: E.append("project %r: type must be one of: %s" % (n, ", ".join(TYPES)))
        if not re.fullmatch(r"[A-Za-z0-9 _-]{0,40}", q.get("parent") or ""): E.append("project %r: parent folder must be a plain name, or empty" % n)
        if (q.get("parent") or "", n.lower()) in seen: E.append("project %r is listed twice" % n)
        seen.add((q.get("parent") or "", n.lower()))
        for k in q:
            if k not in ("name", "type", "parent", "public"): E.append("project %r: unknown entry %r" % (n, k))
    if p.get("role") in roles:
        ok = {e["name"] for rid in {p["role"], "student"} for e in roles[rid]["offered"] + roles[rid].get("optional_with_caution", [])}
        for s in p.get("skills") or []:
            if s not in ok: E.append("skill %r is not in the catalog for the role %r" % (s, p["role"]))
    return E

def load_profile(a):
    if "--profile" not in a: return None
    try: p = json.load(open(a[a.index("--profile") + 1]))
    except Exception as e: sys.exit("cannot read the profile: %s" % e)
    E = validate(p)
    if E: sys.exit("The profile needs fixing before anything is built:\n" + "\n".join("  - " + e for e in E) + "\nOpen wizard.html again, or edit the file.")
    return p

def needs_gh(p):
    kit = set(os.listdir(os.path.join(HERE, "skills")))
    return any(s not in kit for s in (p or {}).get("skills") or [])

def cmd_check(a):
    p = load_profile(a); missing = []
    print("%-10s %-8s %s" % ("program", "status", "what it is for"))
    for name, what, need, how in TOOLS:
        have = bool(shutil.which(name))
        wanted = need is None and name in ("python3", "claude") or (p is None and need is not None) or (need == "skills" and needs_gh(p)) or (isinstance(need, list) and p and set(need) & set(p.get("sources") or []))
        tag = "ok" if have else ("MISSING" if wanted else "not needed" if p else "missing")
        print("%-10s %-8s %s%s" % (name, tag, what, "" if have else "\n%20s get it with: %s" % ("", how)))
        if tag == "MISSING": missing.append(name)
    print("\n" + ("Missing for your answers: %s. See PREREQUISITES.md for what still works without each." % ", ".join(missing) if missing else "Everything your answers need is installed." if p else "Pass --profile to see only what your answers need."))
    return 1 if missing else 0

def describe(skill_md):
    t = open(skill_md, errors="replace").read(); m = re.match(r"---\n(.*?)\n---", t, re.S); fm = m.group(1) if m else ""
    d = re.search(r"^description:\s*(.*?)(?=^\w[\w-]*:|\Z)", fm, re.S | re.M); w = re.search(r"^when_to_use:\s*(.*?)(?=^\w[\w-]*:|\Z)", fm, re.S | re.M)
    return min(1536, len(((d.group(1) if d else "") + (w.group(1) if w else "")).strip())), bool(re.search(r"^disable-model-invocation:\s*true", fm, re.M))

# skills that come with the Claude apps, and the roles that usually use them. Anything else is your call.
USED_BY = {"docx": "*", "pdf": "*", "pptx": ["investor-facing", "assistant-operations"], "xlsx": ["investor-facing", "assistant-operations", "research-data"],
           "deep-research": ["student", "law-student", "research-data", "ai-robotics"], "skill-creator": [], "import-memory": [], "morning": ["assistant-operations"],
           "google-workspace": ["assistant-operations", "investor-facing"], "docs": "*", "computer-use": [], "chrome-browser": "*", "built-in-browser": []}

def cmd_inventory(a):
    p = load_profile(a); role = (p or {}).get("role"); home = os.path.expanduser(os.environ.get("CLAUDE_HOME", "~/.claude")); rows = []
    for dp, dn, fn in os.walk(os.path.join(home, "skills")):
        if "SKILL.md" in fn:
            n, manual = describe(os.path.join(dp, "SKILL.md")); name = os.path.basename(dp); dn[:] = []
            use = USED_BY.get(name)
            verdict = "manual only: costs nothing until you call it" if manual else "your call" if use is None or not role else "keep" if use == "*" or role in use else "probably unused for your role"
            rows.append((name, "app" if os.sep + "synced" + os.sep in dp else "yours", n, verdict))
    rows.sort(key=lambda r: (-r[2], r[0])); tot = sum(r[2] for r in rows if not r[3].startswith("manual"))
    print("Skills Claude lists at the start of every session on this machine (name and description; the body loads only when used)\n")
    print("%-24s %-6s %6s  %s" % ("skill", "from", "chars", "for your role" if role else "note"))
    for r in rows: print("%-24s %-6s %6d  %s" % r)
    print("\n%d skills, about %d characters (roughly %d tokens) in every session before you type anything." % (len(rows), tot, tot // 4))
    try: plug = json.load(open(os.path.join(home, "settings.json"))).get("enabledPlugins") or {}
    except Exception: plug = {}
    on = [k for k, v in plug.items() if v]
    print("Plugins switched on: %s" % (", ".join(on) if on else "none"))
    off = [r[0] for r in rows if r[3] == "probably unused for your role"]
    if off:
        print("\nNothing has been changed. To stop listing the ones marked unused, in this vault only, put this in <vault>/.claude/settings.local.json:\n")
        print(json.dumps({"skillOverrides": {n: "off" for n in off}}, indent=1))
        print("\nOr do the same from inside Claude Code: type /skills, highlight a skill, press Space to change its state, Esc to save.")
        print('\n"off" hides a skill completely; "name-only" keeps its name without the description. Delete the line to bring it back.\nPlugin skills are not affected by this setting: switch a plugin off from /plugin instead.')
    print("Connectors (mail, calendar, drive and so on) also add text to every session; this script cannot see them. Check them in the app's connector settings and switch off what this vault does not use.")
    return 0

WHY = [("CLAUDE.md", "the map Claude reads first: where things are and which rule applies. Kept short on purpose"),
       (".claude/rules/", "five short rules that load only when Claude touches a matching folder, so they cost nothing elsewhere"),
       (".claude/agents/", "source-reader makes notes from a source; verifier checks them and cannot edit. The one that writes is never the one that checks"),
       (".claude/settings.json", "two hooks: a long message gets restated before work starts; a blocked web page is retried in your browser before it is called unavailable"),
       ("_meta/tools/", "scripts that do the checkable parts (is this quote on this page?) so a model is not asked to"),
       ("_meta/kit/", "the catalog of optional skills, each pinned to a reviewed commit. Nothing from it is installed unless you ticked it"),
       (".claude/skills.lock.json", "where every skill and agent came from, so an update can be compared with what you have")]

def cmd_build(a):
    if not a or a[0].startswith("--"): sys.exit(__doc__)
    dest = os.path.abspath(os.path.expanduser(a[0])); p = load_profile(a)
    if p is None: sys.exit("build needs --profile vault-profile.json (the file wizard.html downloads)")
    if needs_gh(p) and not shutil.which("gh"): sys.exit("You ticked a catalog skill, which is fetched with the GitHub command-line program `gh`, and it is not installed.\nInstall it (brew install gh, then gh auth login) or untick the skill in the wizard.")
    cmd = [sys.executable, os.path.join(HERE, "build_vault.py"), dest, "--profile", a[a.index("--profile") + 1]] + (["--dry-run"] if "--dry-run" in a else [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit((r.stderr or r.stdout).strip())
    print(r.stdout.strip())
    if "--dry-run" in a: return 0
    print("\nWhat each piece is for:")
    for f, why in WHY: print("  %-26s %s" % (f, why))
    size = sum(os.path.getsize(os.path.join(dest, f)) for f in ["CLAUDE.md"])
    print("\nRead at the start of every session: CLAUDE.md, %d characters (about %d tokens), plus one line per skill and agent." % (size, size // 4))
    print("\nNext:\n  1. cd %r && claude\n  2. Ask: \"What is in this vault, and how do I add a class?\"\n  3. Put a source in a project's sources/ folder and ask Claude to pull it in.\n  4. python3 %s inventory --profile <your profile>   to see what else Claude loads on this machine." % (dest, os.path.join(HERE, "setup.py")))
    return 0

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("check", "inventory", "build"): sys.exit(__doc__)
    sys.exit({"check": cmd_check, "inventory": cmd_inventory, "build": cmd_build}[a[0]](a[1:]))
