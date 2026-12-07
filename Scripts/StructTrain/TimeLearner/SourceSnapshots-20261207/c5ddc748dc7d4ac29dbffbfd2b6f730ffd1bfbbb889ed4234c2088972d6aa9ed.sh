set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-console-deduplicate-normal-a2"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
OUT="$out" python3 -u - <<'PY' > "$out/verification-and-removal.json"
import hashlib,json,os,shutil,subprocess
from pathlib import Path
root=Path('/home/user/timelearner-refactor/readbacks/s08-native-posttune-console-normal-a2').resolve(strict=True)
repo=Path('/home/user/timelearner-refactor/source-native-posttune-console-evidence-normal-a2')
assert subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()=='3c1751f977b26a6d6a1d82065f34a44c456a1b41'
d=repo/'Reports/StructTrain/TimeLearner/s08-native-posttune-console-normal-a2'
m=json.loads((d/'manifest.json').read_bytes())
archive='72b7f169736b7b9549265cbee911c7ab23d24dde451ea7b2d3736386393a3968'
assert m['archive_sha256']==archive and hashlib.sha256((d/'primary.tar.xz').read_bytes()).hexdigest()==archive
assert (root/'process-exit-status.txt').read_text().strip()=='0'
targets=[(root/name).resolve(strict=True) for name in ['runs','calibration-regressions','calibration-cli-regressions']]
assert all(p.parent==root and p.is_dir() and not (root/p.name).is_symlink() for p in targets)
verified=[];total=0
for p in targets:
 expected={r['path'].removeprefix('native-production/'):r for r in m['files'] if r['path'].startswith('native-production/'+p.name+'/')}
 files={f.relative_to(root).as_posix():f for f in p.rglob('*') if f.is_file()}
 assert set(files)==set(expected),(p,'file set mismatch')
 for f in p.rglob('*'):assert not f.is_symlink(),f
 size=0
 for name,f in files.items():
  r=expected[name];assert f.stat().st_size==r['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256'],f
  size+=r['bytes']
 verified.append({'directory':str(p),'verified_files':len(files),'verified_bytes':size});total+=size
active=[]
for process in Path('/proc').iterdir():
 if not process.name.isdigit():continue
 try:
  if process.stat().st_uid!=os.getuid():continue
  links=[process/'cwd',*(process/'fd').iterdir()]
 except (OSError,ProcessLookupError):continue
 for link in links:
  try:v=link.resolve(strict=True)
  except (OSError,RuntimeError):continue
  if any(v==t or v.is_relative_to(t) for t in targets):
   active.append({'pid':int(process.name),'path':str(v)})
assert not active,active
receipt={'kind':'verified_duplicate_posttune_cache_removal','schema_version':1,
 'source_commit':'3c1751f977b26a6d6a1d82065f34a44c456a1b41','archive_sha256':archive,
 'verified_remote_copy':{'server':'M40','path':'/media/user/Data/TimeLearnerRefactor/readbacks/s08-native-posttune-console-offload-normal-a2/data',
 'verified_members':1146,'verified_bytes':962905002,'receipt_status':0},
 'original_root':str(root),'targets':verified,'verified_duplicate_bytes':total,'active_readers':active,
 'unique_primary_files_removed':0,'free_bytes_before':shutil.disk_usage('/').free}
out=Path(os.environ['OUT']);(out/'planned-removal.json').write_text(json.dumps(receipt,indent=2)+'\n')
for p in targets:shutil.rmtree(p)
receipt['removed_directories']=[str(p) for p in targets]
receipt['free_bytes_after']=shutil.disk_usage('/').free
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
PY
df -h / > "$out/disk-after.txt"

