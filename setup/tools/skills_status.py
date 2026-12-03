#!/usr/bin/env python3
"""Keep track of every installed skill and agent: where it came from and whether it has changed.

    skills_status.py                         show the table; exit 1 if anything is untracked, changed or missing
    skills_status.py init                    record everything installed now as "own (already here)"
    skills_status.py record <name> --source "<where it came from>" [--commit SHA] [--version V]
                                     [--replaces <name>] [--scan "<verdict and report path>"]
    skills_status.py forget <name>           drop a lock entry for something you removed on purpose
    skills_status.py --json                  the same table as data (the monthly review reads this)

The record is ~/.claude/skills.lock.json. For each skill or agent it holds: kind, path, source,
commit or version, the date recorded, what it replaced, the scan verdict, and a fingerprint of
its files. A changed fingerprint means the files were edited after they were recorded: either
record it again on purpose, or find out who changed it.
Nothing here installs or removes anything.
"""
import datetime, hashlib, json, os, sys

HOME = os.path.expanduser("~")
LOCK = os.environ.get("SKILLS_LOCK", os.path.join(HOME, ".claude", "skills.lock.json"))
ROOT = os.environ.get("CLAUDE_HOME", os.path.join(HOME, ".claude"))

def fingerprint(path):
    h = hashlib.sha256()
    if os.path.isfile(path):
        h.update(open(path, "rb").read())
    else:
        for dp, dn, fn in os.walk(path):
            dn[:] = sorted(d for d in dn if d not in ("__pycache__", ".git"))
            for f in sorted(fn):
                if f.endswith((".pyc", ".log")) or f == ".DS_Store" or ".bak-" in f or f in ("state.json", "usage.log"):
                    continue
                p = os.path.join(dp, f); h.update(os.path.relpath(p, path).encode()); h.update(open(p, "rb").read())
    return h.hexdigest()[:16]

def installed():
    out = {}
    sk = os.path.join(ROOT, "skills")
    if os.path.isdir(sk):
        for n in sorted(os.listdir(sk)):
            p = os.path.join(sk, n)
            if os.path.isfile(os.path.join(p, "SKILL.md")): out[n] = {"kind": "skill", "path": p}
    ag = os.path.join(ROOT, "agents")
    if os.path.isdir(ag):
        for f in sorted(os.listdir(ag)):
            if f.endswith(".md"): out[f[:-3]] = {"kind": "agent", "path": os.path.join(ag, f)}
    for v in out.values(): v["fingerprint"] = fingerprint(v["path"])
    return out

def load():
    return json.load(open(LOCK)) if os.path.exists(LOCK) else {}

def save(lock):
    os.makedirs(os.path.dirname(LOCK), exist_ok=True); json.dump(lock, open(LOCK, "w"), indent=1, sort_keys=True)

def opt(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default

def table():
    inst, lock = installed(), load(); rows = []
    for n, i in inst.items():
        l = lock.get(n)
        state = "UNTRACKED" if not l else ("CHANGED since recorded" if l.get("fingerprint") != i["fingerprint"] else "ok")
        rows.append({"name": n, "kind": i["kind"], "state": state, "source": (l or {}).get("source", ""), "commit": (l or {}).get("commit") or (l or {}).get("version") or "",
                     "recorded": (l or {}).get("recorded", ""), "replaces": (l or {}).get("replaces", ""), "scan": (l or {}).get("scan", ""), "path": i["path"]})
    for n, l in lock.items():
        if n not in inst:
            rows.append({"name": n, "kind": l.get("kind", "?"), "state": "MISSING (in the record, not installed)", "source": l.get("source", ""), "commit": l.get("commit", ""), "recorded": l.get("recorded", ""), "replaces": "", "scan": "", "path": l.get("path", "")})
    return rows

def main():
    a = sys.argv[1:]; cmd = a[0] if a and not a[0].startswith("--") else "status"
    today = datetime.date.today().isoformat()
    if cmd == "init":
        inst, lock = installed(), load(); n = 0
        for name, i in inst.items():
            if name not in lock:
                lock[name] = {"kind": i["kind"], "path": i["path"], "source": "own (already here when tracking started)", "recorded": today, "fingerprint": i["fingerprint"]}; n += 1
        save(lock); print("recorded %d new entr%s in %s" % (n, "y" if n == 1 else "ies", LOCK)); return
    if cmd == "record":
        name = a[1]; inst = installed()
        if name not in inst: sys.exit("not installed: " + name)
        src = opt("--source")
        if not src: sys.exit("--source is required: say where it came from (own, or repo and path)")
        lock = load(); i = inst[name]
        lock[name] = {"kind": i["kind"], "path": i["path"], "source": src, "commit": opt("--commit"), "version": opt("--version"), "replaces": opt("--replaces"),
                      "scan": opt("--scan"), "recorded": today, "fingerprint": i["fingerprint"]}
        lock[name] = {k: v for k, v in lock[name].items() if v is not None}
        save(lock); print("recorded %s (%s)" % (name, src)); return
    if cmd == "forget":
        lock = load()
        if lock.pop(a[1], None) is None: sys.exit("no record for " + a[1])
        save(lock); print("forgot " + a[1]); return
    rows = table()
    if "--json" in a:
        print(json.dumps(rows, indent=1)); return
    w = max([len(r["name"]) for r in rows] + [4])
    print("%-*s  %-5s  %-38s  %-10s  %s" % (w, "name", "kind", "state", "recorded", "source")); print("-" * (w + 90))
    for r in rows:
        print("%-*s  %-5s  %-38s  %-10s  %s%s" % (w, r["name"], r["kind"], r["state"], r["recorded"], r["source"][:70], ("  @" + r["commit"][:10]) if r["commit"] else ""))
    bad = [r for r in rows if r["state"] != "ok"]
    print("\n%d installed or recorded; %d need attention" % (len(rows), len(bad)))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
