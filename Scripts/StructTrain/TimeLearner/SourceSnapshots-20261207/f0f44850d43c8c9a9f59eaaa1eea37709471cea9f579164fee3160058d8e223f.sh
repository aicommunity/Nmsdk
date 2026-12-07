set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s09-native-pipeline-interoperation-publish-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd /home/user/timelearner-refactor/source-native-pipeline-publish-normal-a1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks');files={};validation={}
for name,prefix in [('s09-native-pipeline-controls-normal-a2','bounded-training-and-test'),('s09-native-pipeline-calibrated-normal-a1','calibration-and-frozen-evaluation')]:
 root=base/name;assert (root/'process-exit-status.txt').read_text().strip()=='0'
 v=json.loads((root/'validation.json').read_bytes());validation[prefix]=v
 if prefix=='bounded-training-and-test':assert (v['tests'],v['errors'],v['failures'],v['skips'])==(7,0,0,0)
 else:assert v['owned_native_phases']==4 and v['portable_audits']==4
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.log','.txt','.sh'):files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
dest=Path('Reports/StructTrain/TimeLearner/s09-native-pipeline-interoperation-normal-a1');dest.mkdir(parents=True,exist_ok=False)
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for n,b in sorted(files.items()):
  info=tarfile.TarInfo(n);info.size=len(b);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(b))
encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
(dest/'manifest.json').write_bytes(encode({'kind':'timelearner_pipeline_interoperation_bundle','schema_version':1,
 'validation':validation,'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in sorted(files.items())],
 'whole_stage_accepted':False,'all_visual_reports_accepted':False,'scientific_verdict':None}))
(dest/'README.md').write_bytes(('# Cold pipeline calibration interoperation and bounded diagnostics: normal\n\n'
 'Seven real-path controls pass with no skips. One-tick cold Train for Classic-N0/Branch-N1 exports only diagnostic stopped state; actual recognition export rejects that package without creating a destination. One-tick frozen Test preserves all expected trials and has no positive metric.\n\n'
 'Two actual previously cold-trained N1 models (Classic/Branch) pass owned full-grid calibration and subsequent frozen evaluation, with four portable audits. Both declared historical candidate grids yield NonSeparable; this is a valid negative result of that grid and protocol, not proof that every threshold is physically impossible. Training remains SearchUnresolved. These checks cover the restored-base model path; they do not accept calibrated-positive evaluation of this new cold pair. Native source d5ef1fa18221f2ffb3e8efdeb32cccff059226e0; reader/tests b839e87952a0f3e04e30fd13474567371e8a1aab. ASan leak detection is disabled where applicable.\n\n'
 'All raw trials, models, source snapshots, runtime/process records and declared jobs are compressed losslessly. No binaries/full figure caches are stored. All-pattern visual reports for the new calibration-grid probes remain open; earlier fixed-evaluation graphs are a separate receipt. The full original refactoring plan remains active.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
git add --sparse Reports/StructTrain/TimeLearner/s09-native-pipeline-interoperation-normal-a1
git commit -m 'Preserve normal stopped cold training rejection and actual calibration pipeline interoperation'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-native-pipeline-interoperation-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
