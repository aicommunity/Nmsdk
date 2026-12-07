set -euo pipefail
base=/home/user/timelearner-refactor/history-cleanup-20261030-a1
trap 'status=$?; printf "%s\n" "$status" > "$base/clone-backup-exit-status.txt"' EXIT
BASE="$base" python3 -u - <<'PY' > "$base/clone-backup.log" 2>&1
import os,json,subprocess,hashlib,zipfile
from pathlib import Path
base=Path(os.environ["BASE"]);inv=json.loads((base/"inventory-elder1.json").read_text())
dest=base/"clone-backups";dest.mkdir(mode=0o700)
records=[]
for index,repo in enumerate(inv["root_repositories"]):
 source=Path(repo["representative"]);common=Path(repo["common"]);folder=dest/f"repo-{index:02d}";folder.mkdir(mode=0o700)
 bundle=folder/"before.bundle"
 with (folder/"bundle-create.log").open("w") as log:
  p=subprocess.run(["git","-C",str(source),"bundle","create",str(bundle),"--all","--reflog"],stdout=log,stderr=subprocess.STDOUT)
 if p.returncode:
  records.append({"source":str(source),"common":str(common),"bundle_exit":p.returncode,"backup_valid":False})
  (base/"clone-backups.json").write_text(json.dumps(records,indent=2)+"\n")
  raise SystemExit(p.returncode)
 with (folder/"bundle-verify.log").open("w") as log:
  subprocess.run(["git","-C",str(source),"bundle","verify",str(bundle)],stdout=log,stderr=subprocess.STDOUT,check=True)
 metadata=folder/"git-metadata.zip"
 paths=[]
 for name in ("config","config.worktree","HEAD","packed-refs","shallow","index","info/sparse-checkout"):
  p=common/name
  if p.is_file():paths.append(p)
 for name in ("logs","refs","worktrees"):
  directory=common/name
  if directory.is_dir():
   for p in directory.rglob("*"):
    if p.is_file() and (name!="worktrees" or p.name in ("HEAD","gitdir","commondir","config.worktree","index","sparse-checkout") or "logs" in p.relative_to(directory).parts):
     paths.append(p)
 with zipfile.ZipFile(metadata,"x",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(set(paths)):z.write(p,p.relative_to(common).as_posix())
 os.chmod(bundle,0o600);os.chmod(metadata,0o600)
 def sha(p):
  h=hashlib.sha256()
  with p.open("rb") as f:
   for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
  return h.hexdigest()
 record={"source":str(source),"common":str(common),"bundle_exit":0,"bundle_verify_exit":0,"bundle_bytes":bundle.stat().st_size,"bundle_sha256":sha(bundle),"metadata_bytes":metadata.stat().st_size,"metadata_sha256":sha(metadata),"worktrees":len(repo["worktrees"]),"stash_entries":len(repo["stashes"]),"backup_valid":True}
 records.append(record);print(json.dumps(record),flush=True)
 (base/"clone-backups.json").write_text(json.dumps(records,indent=2)+"\n")
PY
