set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s09-native-pipeline-publish-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd /home/user/timelearner-refactor/source-native-pipeline-publish-normal-a1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks')
sources=[["s09-native-pipeline-cli-normal-a2","owned-cli"],["s09-native-pipeline-controls-normal-a1","controls"],["s09-native-pipeline-cli-normal-a1","failed-reader-session-id"]]
files={};validation={}
for name,prefix in sources:
 root=base/name;terminal=(root/'process-exit-status.txt').read_text().strip()
 assert terminal==('1' if prefix=='failed-reader-session-id' else '0'),(name,terminal)
 if prefix=='owned-cli':
  v=json.loads((root/'validation.json').read_bytes());assert v['owned_native_phases']==12 and v['portable_audits']==12
 if prefix=='controls':
  v=json.loads((root/'validation.json').read_bytes());assert (v['tests'],v['errors'],v['failures'],v['skips'])==(6,0,0,0)
 if (root/'validation.json').exists():validation[prefix]=json.loads((root/'validation.json').read_bytes())
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.ini','.sh'):
   files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
dest=Path('Reports/StructTrain/TimeLearner/s09-native-pipeline-owned-normal-a1');dest.mkdir(parents=True,exist_ok=False)
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
manifest={'kind':'timelearner_owned_native_pipeline_bundle','schema_version':1,'native_root':'d5ef1fa18221f2ffb3e8efdeb32cccff059226e0',
 'validation':validation,'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in sorted(files.items())],
 'whole_stage_accepted':False,'independent_partition_verified':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_bytes(('# Owned cold native pipeline: normal\n\n'
 'Four actual cold Train -> recognition export -> fixed frozen evaluation cases (Classic/Branch x N0/N1 at 2000 Hz), twelve owned production CLI processes and twelve portable audits. All source primary JSON/CSV, model packages, initial readbacks, runtime/process records, declarations and manifests are preserved losslessly. Six adversarial controls pass without skips, including two actual one-tick evaluation cancellations that preserve the whole expected design and frozen model.\n\n'
 'Native source: d5ef1fa18221f2ffb3e8efdeb32cccff059226e0. Reader normal cfb09d3 / ASan c8bb72b; controls c8bb72b. The failed initial normal reader 27fc5e3 session-ID expectation is preserved in the normal bundle; its correction did not change the binary. ASan leak detection is disabled.\n\n'
 'Training remains search_unresolved in every case. Valid fixed-threshold evaluation can be all-silent and is not Exact or scientific 8/8. This does not accept the full PostTune/physics/frequency/mode matrix, independent data partitioning, common queue or complete original stages. Full figure caches stay on M40; no binaries are stored in this bundle.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
git add --sparse Reports/StructTrain/TimeLearner/s09-native-pipeline-owned-normal-a1
git commit -m 'Preserve normal owned cold native pipeline full primary evidence and adversarial controls'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-native-pipeline-owned-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
