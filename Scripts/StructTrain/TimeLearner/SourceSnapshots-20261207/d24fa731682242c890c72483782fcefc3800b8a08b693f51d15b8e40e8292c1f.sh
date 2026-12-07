set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-calibration-worker-evidence-normal-a1"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd "$base/source-calibration-worker-evidence-normal-a1"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-calibration-worker-normal-a2';reader=base/'s08-calibration-worker-audit-normal-a2';previous=base/'s08-calibration-worker-audit-normal-a1'
for root in (native,reader,previous):assert (root/'process-exit-status.txt').read_text().strip()=='0',str(root)
assert load(native/'validation.json')['native_jobs']==6
for root in (reader,previous):
 v=load(root/'validation.json');assert (v['tests'],v['failures'],v['errors'],v['skips'])==(6,0,0,0)
audits=[]
for top in ('Classic','Branch'):
 path=reader/'native-cli'/top/'run-manifest.json'
 audits.append({'topology':top,'audit':audit_run_manifest(path)})
assert all(a['audit']['full_grid_model_binding_verified'] for a in audits)
failed=base/'s08-calibration-worker-normal-a1'
assert (failed/'process-exit-status.txt').read_text().strip()=='2' and 'GetStorage' in (failed/'build.log').read_text()
files={}
for root,prefix in ((native,'native-production'),(reader,'independent-a2'),(previous,'independent-a1'),(failed,'failed-build-a1'),(base/'s08-calibration-grid-normal-a2/native','source-primary')):
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini','.sh'):
   files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
encode=lambda value:(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
files['portable-run-audits.json']=encode(audits)
dest=Path('Reports/StructTrain/TimeLearner/s08-calibration-worker-normal-a1');dest.mkdir(parents=True,exist_ok=False)
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
manifest={'kind':'timelearner_native_calibration_worker_bundle','schema_version':1,'flavor':'normal',
 'native_root':'8aae62d7699df149ca8dcd810fadb17347452997','native_pulse':'a5671e96b517c5f71ffba54433484d768870f32e',
 'native_console_jobs':6,'reader_root':'819f0d9c4ea54e961ae82c658fae3f33f5565f20','reader':load(reader/'validation.json'),
 'previous_reader_root':'0d8494b1530144ebdbff8b61140258def77ec252','previous_reader':load(previous/'validation.json'),
 'portable_run_audits':audits,'source_training_outcome':'search_unresolved',
 'counting_note':'Six tests overlap the prior six-test reader gate; each reader executes two actual owned CLI calibrations. These are deterministic controls, not independent scientific retrains.',
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()} for n,d in sorted(files.items())],
 'asan_accepted':False,'visual_reports_accepted':False,'full_experiment_pipeline_accepted':False,'stage_8_accepted':False,
 'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_bytes(('# Production Console calibration: normal\n\n'
 'Elder passed six actual standard Console jobs: Classic/Branch each Calibrated, full-grid NonSeparable and prefix BudgetExhausted. No GTest bootstrap or alternate scheduler is used. Shared strict proof codecs decode declared job requests/specifications; the worker calculates the native model once per tick and calls the common transaction between ticks.\n\n'
 'Reader-a2 passed six tests, including actual calibrate run CLI calls for both topologies, primary snapshots, owned PID/runtime provenance, portable RunManifest analyze and rejection of a fully rehashed wrong runtime binding. Complete grid removal, model replacement and changed original declarations are also rejected. Reader-a1 passed an overlapping six tests before the portable manifest extension; its two actual CLI runs are preserved as a precursor format, not silently upgraded to the final manifest schema. Portable audits of both a2 runs passed again at packaging.\n\n'
 'The lossless archive contains all source primary CSV/models, all six native jobs and their observations/models, both readers including four owned CLI runs, runtime receipts and the initial compiler failure (missing public core accessor include, fixed before native execution). No binaries or full plot cache are stored. Source Train remains search_unresolved. Full scientific ConditionSpec, Train/export/evaluate scheduling, full PostTune/mode/profile matrix, all-pattern visual receipts and ASan acceptance remain separate gates. Scientific verdict is null.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'portable_runs_verified':len(audits)}))
PY
git add Reports/StructTrain/TimeLearner/s08-calibration-worker-normal-a1
git commit -m 'Preserve production calibration jobs owned CLI runs and portable model grid bindings'
git -c push.recurseSubmodules=no push origin HEAD
test "$(git ls-remote origin refs/heads/codex/timelearner-calibration-worker-evidence-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
