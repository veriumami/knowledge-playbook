#!/usr/bin/env python3
"""One command that proves every checker still fails on bad input and passes on good input.

Usage:
    python3 selftest.py            # run everything
    python3 selftest.py --quiet    # only failures and the total

A checker that cannot fail is worse than no checker. Each row below feeds a tool a known
input and states what must happen. Run this after changing any tool, before trusting a
result, and before a push. No model is involved; it takes a few seconds.
"""
import hashlib, importlib.util, json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VAULT = os.path.dirname(os.path.dirname(HERE))
HOME = os.path.expanduser("~")
GATE = os.path.join(HOME, ".claude/skills/agent-watchdog/scripts/agent_gate.sh")
INTAKE = os.path.join(HOME, ".claude/hooks/long_prompt_intake.sh")
PLAYBOOK = os.path.join(VAULT, "playbook")
rows = []

def rec(tool, case, expect, got, ok):
    rows.append((tool, case, expect, got, "PASS" if ok else "FAIL"))

def sh(cmd, inp=None, cwd=None, env=None):
    r = subprocess.run(cmd, input=inp, capture_output=True, text=True, cwd=cwd, env=env)
    return r.returncode, r.stdout + r.stderr

def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

T = tempfile.mkdtemp(prefix="selftest-")
try:
    # ---- extract.py page check
    ex = load("extract")
    good = ("Conditional probability. Suppose the conditioning event B has occurred. Restrict the sample space to the event B. "
            "The overlap gives the outcomes that also belong to the other event. Divide the probability of the overlap by the "
            "probability of the conditioning event. This is the definition and it is used in the law of total probability.")
    cases = [
        ("clean page", good, True),
        ("empty page", "   ", False),
        ("doubled glyphs", " ".join("".join(c * 2 for c in w) for w in good.split()), False),
        ("letters scrambled", " ".join("".join(random.Random(i).sample(w, len(w))) for i, w in enumerate(good.split())), False),
        ("no vowels", " ".join("".join(c for c in w if c.lower() not in "aeiouy") or "x" for w in good.split()), False),
        ("mostly symbols", "§§§ ∑∑∑ ### @@@ %%% ^^^ &&& *** ((( ))) ___ +++ === ~~~ ||| \\\\\\ /// <<< >>> ??? !!! abc", False),
    ]
    for name, text, want in cases:
        ok, why = ex.check(text)
        rec("extract.check", name, "accept" if want else "reject", "accept" if ok else "reject: " + why[:50], ok == want)
    # documented limits: these SHOULD be rejected in an ideal world; the row passes only while the limit is still documented
    limit_doc = "LIMIT" in (ex.check.__doc__ or "")
    for name, text in [("real words, shuffled order (known limit)", " ".join(random.Random(7).sample(good.split(), len(good.split())))),
                       ("fluent text from the wrong page (known limit)", "The quarterly revenue of the company rose in the third quarter and the board of directors approved a dividend for the shareholders of record at the end of the month in line with the policy set by the committee and reported in the filing.")]:
        ok, _ = ex.check(text)
        rec("extract.check", name, "accepted, and the limit is documented in the script", "accepted" if ok else "rejected", ok and limit_doc)

    # ---- compare_reads.py
    a, b = os.path.join(T, "a"), os.path.join(T, "b"); os.makedirs(a); os.makedirs(b)
    def pair(n, x, y):
        open(os.path.join(a, "page-%04d.txt" % n), "w").write(x); open(os.path.join(b, "page-%04d.txt" % n), "w").write(y)
    pair(1, "Same text here, value 17.\n", "Same  text here,\nvalue 17.\n")
    code, out = sh([sys.executable, os.path.join(HERE, "compare_reads.py"), a, b])
    rec("compare_reads", "identical apart from spacing", "exit 0", "exit %d" % code, code == 0)
    pair(1, "The mean was 3.20 and n = 412 stores.\n", "The mean was 3.20 and n = 421 stores.\n")
    code, out = sh([sys.executable, os.path.join(HERE, "compare_reads.py"), a, b])
    rec("compare_reads", "one digit differs (412 vs 421)", "exit 1, names both numbers", "exit %d" % code, code == 1 and "412" in out and "421" in out)
    pair(1, "The estimate is positive and significant.\n", "The estimate is negative and significant.\n")
    code, out = sh([sys.executable, os.path.join(HERE, "compare_reads.py"), a, b])
    rec("compare_reads", "one word differs (positive vs negative)", "exit 1", "exit %d" % code, code == 1)
    os.remove(os.path.join(b, "page-0001.txt"))
    code, out = sh([sys.executable, os.path.join(HERE, "compare_reads.py"), a, b])
    rec("compare_reads", "page missing from one read", "exit 1", "exit %d" % code, code == 1)

    # ---- cite_check.py
    exd = os.path.join(T, "ex"); os.makedirs(exd)
    open(os.path.join(exd, "page-0001.txt"), "w").write('The sample had 412 stores. Mean price was $3.20, a 4.5% rise.\n"If it is not in a source, it does not exist."\n')
    open(os.path.join(exd, "page-0002.txt"), "w").write("The second site covered 1,250 households in 2019.\n")
    def note(lines):
        p = os.path.join(T, "note.md"); open(p, "w").write("# Note\n" + "\n".join("- " + l for l in lines) + "\n"); return p
    cc = os.path.join(HERE, "cite_check.py")
    code, out = sh([sys.executable, cc, note(["The sample had 412 stores (p. 1).", "Mean price was 3.2 dollars, up 4.50% (p. 1).",
                    'The rule: "If it is not in a source, it does not exist." (p. 1)', "The second site covered 1250 households (p. 2)."]), exd])
    rec("cite_check", "correct note, number formats vary", "exit 0", "exit %d" % code, code == 0)
    for case, line, must in [("wrong number", "The sample had 421 stores (p. 1).", "NOT FOUND"),
                             ("right number, wrong page", "The second site covered 1,250 households (p. 1).", "ELSEWHERE"),
                             ("altered quotation", 'The rule: "If it is not in the source, it cannot exist." (p. 1)', "NOT FOUND"),
                             ("cited page does not exist", "Mean price was 3.20 (p. 7).", "NO SUCH PAGE")]:
        code, out = sh([sys.executable, cc, note([line]), exd])
        rec("cite_check", case, "exit 1 with " + must, "exit %d%s" % (code, "" if must in out else ", message missing"), code == 1 and must in out)
    code, out = sh([sys.executable, cc, note(["There were 99 clerks."]), exd, "--strict"])
    rec("cite_check", "number with no citation (--strict)", "exit 1 with UNCITED", "exit %d" % code, code == 1 and "UNCITED" in out)

    # ---- playbook audit.py (run on a copy)
    if os.path.exists(os.path.join(PLAYBOOK, "audit.py")):
        pb = os.path.join(T, "pb"); shutil.copytree(PLAYBOOK, pb, ignore=shutil.ignore_patterns(".git"))
        src = open(os.path.join(PLAYBOOK, "audit.py")).read()
        import re
        ac = os.path.join(T, "audit_copy.py"); open(ac, "w").write(re.sub(r'^PB = .*$', 'PB = %r' % pb, src, count=1, flags=re.M))
        code, out = sh([sys.executable, ac])
        rec("playbook audit", "clean copy", "0 mismatches", "MISMATCH" in out and "MISMATCH=  0" in out.split("TOTAL")[-1] and "ok" or out[-80:], "No MISMATCH" in out)
        open(os.path.join(pb, "10-wellness.md"), "a").write("\nSee [missing](sources/does-not-exist.md).\n")
        code, out = sh([sys.executable, ac])
        rec("playbook audit", "planted dead link", "reports the dead link", "reported" if "does-not-exist.md" in out else "missed", "does-not-exist.md" in out)

    # ---- spawn gate
    if os.path.exists(GATE):
        for case, payload, want in [
            ("unrailed extraction", {"prompt": "Extract this paper into a markdown note", "description": "x", "subagent_type": "general-purpose"}, 2),
            ("railed extraction", {"prompt": "No-inference rules: say NOT VERIFIED. Extract the paper pages 1-18, one paper only. An independent verifier will check.", "description": "x", "subagent_type": "general-purpose"}, 0),
            ("source-reader with a segment", {"prompt": "Extract the paper into markdown, pages 1-18 of a.pdf", "description": "x", "subagent_type": "source-reader"}, 0),
            ("source-reader with no segment", {"prompt": "Extract this paper into a markdown note", "description": "x", "subagent_type": "source-reader"}, 2),
            ("ordinary code search", {"prompt": "Find where the css variable is defined", "description": "search", "subagent_type": "Explore"}, 0)]:
            code, out = sh(["bash", GATE], inp=json.dumps({"tool_input": payload}))
            rec("spawn gate", case, "refused" if want == 2 else "allowed", "refused" if code == 2 else ("allowed" if code == 0 else "exit %d" % code), code == want)

    # ---- long-prompt intake hook
    if os.path.exists(INTAKE):
        code, out = sh(["bash", INTAKE], inp=json.dumps({"prompt": "short ask"}))
        rec("intake hook", "short message", "silent", "silent" if not out.strip() else "spoke", not out.strip())
        code, out = sh(["bash", INTAKE], inp=json.dumps({"prompt": "word " * 200}))
        rec("intake hook", "1000-character message", "reminder", "reminder" if "Intake reminder" in out else "silent", "Intake reminder" in out)
        code, out = sh(["bash", INTAKE], inp=json.dumps({"prompt": "/somecommand " + "word " * 200}))
        rec("intake hook", "long slash command", "silent", "silent" if not out.strip() else "spoke", not out.strip())

    # ---- private scan
    ps = os.path.join(HERE, "private_scan.sh")
    if os.path.exists(ps):
        planted = os.path.join(T, "planted"); os.makedirs(planted)
        env = dict(os.environ, DEVELOPER_DIR="/Library/Developer/CommandLineTools")
        g = "/Library/Developer/CommandLineTools/usr/bin/git"
        g = g if os.path.exists(g) else "git"
        sh([g, "init", "-q"], cwd=planted, env=env)
        open(os.path.join(planted, "n.md"), "w").write("the review page pass" + "word = " + "Hunter2" + "hunter2\n")
        sh([g, "add", "n.md"], cwd=planted, env=env)   # the planted string is split above so this file never trips the scan itself
        code, out = sh(["bash", ps, planted], env=env)
        rec("private scan", "planted password in a tracked file", "exit 1, file named", "exit %d" % code, code == 1 and "n.md" in out)
        code2, out2 = sh(["bash", ps], env=env)
        rec("private scan", "the real public folders", "clean", "clean" if code2 == 0 else "HITS: " + out2[:120].replace("\n", " "), code2 == 0)

    # ---- new_project.py: same inputs, same output
    def tree_hash(root):
        h = hashlib.sha256()
        for dp, dn, fn in sorted(os.walk(root)):
            dn.sort()
            for f in sorted(fn):
                p = os.path.join(dp, f); h.update(os.path.relpath(p, root).encode()); h.update(open(p, "rb").read())
        return h.hexdigest()
    hashes = []
    for i in (1, 2):
        v = os.path.join(T, "vault%d" % i); os.makedirs(os.path.join(v, ".claude", "rules"))
        open(os.path.join(v, "CLAUDE.md"), "w").write("# Map\n\n## Map\n\n| Folder | Holds | Rules |\n|---|---|---|\n| `_meta/` | notes | none |\n\n## Other\n")
        for r in ("course-work", "cited-work", "personal", "public-output"):
            open(os.path.join(v, ".claude", "rules", r + ".md"), "w").write('---\npaths:\n  - "x/**"\n---\n\n# %s\n' % r)
        np = os.path.join(HERE, "new_project.py")
        c1, _ = sh([sys.executable, np, "STAT 4205 Regression", "--type", "course", "--vault", v])
        c2, _ = sh([sys.executable, np, "Fiscal Paper", "--type", "research", "--public", "--vault", v])
        if i == 1:
            c3, _ = sh([sys.executable, np, "Fiscal Paper", "--type", "research", "--vault", v])
            rec("new_project", "folder already exists", "refuse (exit 1)", "exit %d" % c3, c3 == 1)
            c4, _ = sh([sys.executable, np, "../escape", "--type", "build", "--vault", v])
            rec("new_project", "name tries to leave the vault", "refuse (exit 1)", "exit %d" % c4, c4 == 1 and not os.path.exists(os.path.join(T, "escape")))
            s = open(os.path.join(v, "CLAUDE.md")).read(); r1 = open(os.path.join(v, ".claude/rules/course-work.md")).read(); r2 = open(os.path.join(v, ".claude/rules/public-output.md")).read()
            okmap = "`school/STAT 4205 Regression/`" in s and "`Fiscal Paper/`" in s and "school/STAT 4205 Regression/**" in r1 and "Fiscal Paper/**" in r2
            rec("new_project", "map row and rule paths written", "both present", "present" if okmap else "missing", okmap and c1 == 0 and c2 == 0)
        hashes.append(tree_hash(v))
    rec("new_project", "same inputs in two empty vaults", "identical trees", "identical" if hashes[0] == hashes[1] else "DIFFER", hashes[0] == hashes[1])
finally:
    shutil.rmtree(T, ignore_errors=True)

quiet = "--quiet" in sys.argv
w = max(len(r[0]) for r in rows)
for tool, case, expect, got, st in rows:
    if quiet and st == "PASS": continue
    print("%-4s  %-*s  %-44s expected: %s; got: %s" % (st, w, tool, case, expect, got))
bad = sum(r[4] != "PASS" for r in rows)
print("\n%d checks, %d passed, %d failed" % (len(rows), len(rows) - bad, bad))
sys.exit(1 if bad else 0)
