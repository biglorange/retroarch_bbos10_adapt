#!/bin/sh
# Ensure independent project repositories exist according to projects/repositories.json.
# Existing valid Git repositories are never overwritten. Missing projects with no
# configured remote are reported as REMOTE_PENDING; URLs are never guessed.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
REG="$PROJECT_ROOT/projects/repositories.json"
[ -f "$REG" ] || { echo "missing $REG" >&2; exit 1; }
python3 - "$REG" "$PROJECT_ROOT" <<'PY'
import json, os, subprocess, sys
reg=json.load(open(sys.argv[1])); root=sys.argv[2]
missing_remote=[]
for p in reg['projects']:
    path=os.path.join(root,p['path'])
    if os.path.isdir(path) and os.path.isdir(os.path.join(path,'.git')):
        try:
            subprocess.check_output(['git','-C',path,'rev-parse','--is-inside-work-tree'],stderr=subprocess.DEVNULL)
            head=subprocess.check_output(['git','-C',path,'rev-parse','--short','HEAD'],text=True).strip()
            print(f"OK {p['name']}: existing Git repository at {p['path']} (HEAD {head}), not overwritten")
            continue
        except Exception:
            pass
    if os.path.isdir(path) and os.listdir(path):
        print(f"ERROR {p['name']}: {p['path']} exists but is not a valid Git repository; refusing to overwrite", file=sys.stderr)
        sys.exit(1)
    url=p.get('remote_url') or (p.get('remotes') or {}).get('origin')
    if not url:
        print(f"REMOTE_PENDING {p['name']}: {p['path']} missing and no remote configured; not guessing URL")
        missing_remote.append(p['name'])
        continue
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.check_call(['git','clone',url,path])
    print(f"CLONED {p['name']}: {url} -> {p['path']}")
if missing_remote:
    print("REMOTE_PENDING projects:", ", ".join(missing_remote))
PY
