#!/usr/bin/env python3
"""Install ONE catalog skill folder at its pinned commit. Nothing else from the repo comes along.

    install_skill.py <skill name> --to <skills dir> [--catalog catalog.json] [--dry-run]

Reads the entry from the catalog (repo, path, commit), lists that one folder at that commit with
`gh api`, and writes its files. Refuses: a skill not in the catalog's "offered" or
"optional_with_caution" lists, an entry without a commit, an existing destination, any file outside
the skill's own folder, and any single file over 400 KB. Kit skills ("this kit") are copied from
the kit folder. It records nothing: run skills_status.py record afterwards (the caller does).
"""
import base64, json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))

def find(cat, name):
    for r in cat["roles"]:
        for k in ("offered", "optional_with_caution"):
            for s in r.get(k) or []:
                if s["name"] == name: return s, r["id"], k
    return None, None, None

def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode: sys.exit("gh api failed for %s: %s" % (path, r.stderr.strip()[:200]))
    return json.loads(r.stdout)

def main():
    a = sys.argv[1:]
    if not a or "--to" not in a: sys.exit(__doc__)
    name, to = a[0], os.path.abspath(a[a.index("--to") + 1]); dry = "--dry-run" in a
    cat = json.load(open(a[a.index("--catalog") + 1] if "--catalog" in a else os.path.join(HERE, "catalog.json")))
    s, role, status = find(cat, name)
    if not s: sys.exit("refusing: %s is not offered in the catalog" % name)
    dest = os.path.join(to, name)
    if os.path.exists(dest): sys.exit("refusing: %s already exists" % dest)
    if s["source"] == "this kit":
        src = os.path.join(HERE, "skills", name)
        if not os.path.isdir(src): sys.exit("kit skill folder missing: " + src)
        if not dry: shutil.copytree(src, dest)
        print(json.dumps({"name": name, "source": "this kit", "commit": None, "files": sorted(os.listdir(src)), "role": role, "status": status})); return
    if not s.get("commit"): sys.exit("refusing: no pinned commit for " + name)
    repo, path = s["source"].split(":", 1); folder = os.path.dirname(path)
    tree = gh("repos/%s/git/trees/%s?recursive=1" % (repo, s["commit"]))
    files = [t for t in tree["tree"] if t["type"] == "blob" and t["path"].startswith(folder + "/")]
    if not any(t["path"] == path for t in files): sys.exit("refusing: %s not found at the pinned commit" % path)
    big = [t["path"] for t in files if t.get("size", 0) > 400000]
    if big: sys.exit("refusing: file over 400 KB: " + ", ".join(big))
    out = []
    for t in files:
        rel = os.path.relpath(t["path"], folder)
        if rel.startswith(".."): sys.exit("refusing: path escapes the skill folder: " + t["path"])
        out.append(rel)
        if dry: continue
        blob = gh("repos/%s/git/blobs/%s" % (repo, t["sha"]))
        p = os.path.join(dest, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(base64.b64decode(blob["content"]))
    print(json.dumps({"name": name, "source": s["source"], "commit": s["commit"], "files": sorted(out), "role": role, "status": status}))

if __name__ == "__main__":
    main()
