#!/usr/bin/env python3
"""Build a vault from a profile, the same way every time. No model in this script.

    build_vault.py <destination folder> --profile profile.json [--dry-run]

Profile (JSON):
    {"owner": "label for the map heading (not a real name is fine)",
     "role": "student | law-student | investor-facing | assistant-operations | research-data | ai-robotics",
     "learning": "worked-examples | questions | recall | none",
     "projects": [{"name": "Probability II", "type": "course", "parent": "school"}, ...],
     "skills": ["names from the catalog to install, each a single folder at its pinned commit"]}
(setup.py checks a profile strictly before calling this; "version" and "sources" are read there, not here.)

What it writes, all inside the destination (nothing in the home folder):
    CLAUDE.md                     the map and routing rules
    .claude/rules/*.md            path-scoped rules
    .claude/agents/               source-reader and verifier
    .claude/skills/<name>/        the chosen skills only
    .claude/settings.json         two hooks: long-message intake, and the access ladder on failed fetches
    .claude/skills.lock.json      where every skill and agent came from
    _meta/tools/, _meta/kit/      the scripts and the catalog
    one folder per project        made by new_project.py
It refuses a destination that already has a CLAUDE.md.
"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "tools") if os.path.isdir(os.path.join(HERE, "tools")) else os.path.join(os.path.dirname(HERE), "tools")   # published kit, else the vault it is developed in
SHIP = ["extract.py", "compare_reads.py", "cite_check.py", "clearcheck.py", "compare_items.py", "ingest.py", "source_check.py", "needed_sources.py",
        "skills_status.py", "new_project.py", "profiles"]
LEARN = {"worked-examples": ("learn-by-worked-examples", "Worked example first: show one complete instance, then I try a close variant. Use the `learn-by-worked-examples` skill when I ask to be taught."),
         "questions": ("learn-by-questions", "By being asked: question-led, one question at a time, progress saved to a file. Use the `learn-by-questions` skill when I ask to be taught or quizzed."),
         "recall": ("recall-drills", "Short recall drills from my own sources. Use the `recall-drills` skill when I ask to be drilled."),
         "none": (None, "No preference recorded.")}

def run(cmd, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if r.returncode: sys.exit("failed: %s\n%s" % (" ".join(cmd), (r.stderr or r.stdout)[-400:]))
    return r.stdout

def main():
    a = sys.argv[1:]
    if not a or "--profile" not in a: sys.exit(__doc__)
    dest = os.path.abspath(a[0]); prof = json.load(open(a[a.index("--profile") + 1])); dry = "--dry-run" in a
    if os.path.exists(os.path.join(dest, "CLAUDE.md")): sys.exit("refusing: %s already has a CLAUDE.md" % dest)
    learn = prof.get("learning", "none")
    if learn not in LEARN: sys.exit("learning must be one of: " + ", ".join(LEARN))
    skills = list(dict.fromkeys(([LEARN[learn][0]] if LEARN[learn][0] else []) + list(prof.get("skills") or [])))
    plan = ["CLAUDE.md", ".claude/rules (5)", ".claude/agents (2)", ".claude/settings.json", "_meta/tools", "_meta/kit/catalog"] + ["skill: " + s for s in skills] + ["project: %s (%s)" % (p["name"], p["type"]) for p in prof.get("projects") or []]
    if dry: print("\n".join("would create " + p for p in plan)); return
    C = os.path.join(dest, ".claude")
    for d in ("rules", "agents", "skills", "hooks"): os.makedirs(os.path.join(C, d), exist_ok=True)
    os.makedirs(os.path.join(dest, "_meta", "kit"), exist_ok=True)
    t = open(os.path.join(HERE, "vault", "CLAUDE.template.md")).read()
    open(os.path.join(dest, "CLAUDE.md"), "w").write(t.replace("{owner_line}", prof.get("owner") or "My vault").replace("{learning_line}", LEARN[learn][1]))
    for sub in ("rules", "agents", "hooks"):
        for f in sorted(os.listdir(os.path.join(HERE, "vault", sub))): shutil.copy2(os.path.join(HERE, "vault", sub, f), os.path.join(C, sub, f))
    for f in SHIP:
        s, d = os.path.join(TOOLS, f), os.path.join(dest, "_meta", "tools", f)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)
    for f in ("catalog.json", "catalog.md"): shutil.copy2(os.path.join(HERE, f), os.path.join(dest, "_meta", "kit", f))
    hook = lambda f: {"hooks": [{"type": "command", "command": 'bash "$CLAUDE_PROJECT_DIR/.claude/hooks/%s"' % f}]}
    json.dump({"hooks": {"UserPromptSubmit": [hook("long_prompt_intake.sh")],
                         "PostToolUse": [dict(hook("fetch_failed.sh"), matcher="WebFetch|WebSearch")],
                         "PostToolUseFailure": [dict(hook("fetch_failed.sh"), matcher="WebFetch|WebSearch")]}}, open(os.path.join(C, "settings.json"), "w"), indent=1)
    env = dict(os.environ, CLAUDE_HOME=C, SKILLS_LOCK=os.path.join(C, "skills.lock.json")); st = os.path.join(dest, "_meta", "tools", "skills_status.py")
    for ag in ("source-reader", "verifier"): run([sys.executable, st, "record", ag, "--source", "this kit"], env)
    for s in skills:
        info = json.loads(run([sys.executable, os.path.join(HERE, "install_skill.py"), s, "--to", os.path.join(C, "skills")]).strip().splitlines()[-1])
        cmd = [sys.executable, st, "record", s, "--source", info["source"]] + (["--commit", info["commit"]] if info["commit"] else []) + ["--scan", "catalog: " + info["status"]]
        run(cmd, env)
    for p in prof.get("projects") or []:
        cmd = [sys.executable, os.path.join(dest, "_meta", "tools", "new_project.py"), p["name"], "--type", p["type"], "--vault", dest]
        if p.get("parent") is not None: cmd += ["--parent", p["parent"]]
        if p.get("public"): cmd += ["--public"]
        run(cmd)
    print("built %s\n%s" % (dest, "\n".join("  " + p for p in plan)))

if __name__ == "__main__":
    main()
