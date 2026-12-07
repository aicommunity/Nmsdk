set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s08-calibration-worker-evidence-normal-a2
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd /home/user/timelearner-refactor/source-calibration-worker-evidence-normal-a2
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest
base=Path('/home/user/timelearner-refactor/readbacks')
controls=base/'s08-calibration-worker-controls-normal-a3'
provenance=base/'s08-calibration-worker-provenance-normal-a4'
assert (controls/'process-exit-status.txt').read_text().strip()=='0'
for root,n in ((controls,2),(provenance,11)):
 v=load(root/'validation.json');assert (v['tests'],v['failures'],v['errors'],v['skips'])==(n,0,0,0)
if 'normal'=='normal':
 assert (provenance/'process-exit-status.txt').read_text().strip()=='1'
 assert load(provenance/'metadata-recovery.json')['recovered'] is True
else:
 assert (provenance/'process-exit-status.txt').read_text().strip()=='0'
assert load(provenance/'actual-compile-commands.json')['same_executable_and_ini_as_original_manifest'] is True
audits=[]
for top in ('Classic','Branch'):
 path=controls/'native-cli'/(top+'-tick-control')/'attempt/run-manifest.json'
 audit=audit_run_manifest(path);assert audit['full_grid_model_binding_verified'] is False
 audits.append({'scope':top+' one-tick diagnostic','audit':audit})
sources=[(controls,'bounded-and-strict-controls'),(provenance,'runtime-provenance')]
comparison=[]
if 'normal'=='asan':
 native=base/'s08-calibration-worker-asan-a1'
 reader=base/'s08-calibration-worker-audit-asan-a2';prior=base/'s08-calibration-worker-audit-asan-a1'
 for root,n in ((reader,6),(prior,6)):
  assert (root/'process-exit-status.txt').read_text().strip()=='0'
  v=load(root/'validation.json');assert (v['tests'],v['failures'],v['errors'],v['skips'])==(n,0,0,0)
 assert (native/'process-exit-status.txt').read_text().strip()=='0' and load(native/'validation.json')['native_jobs']==6
 sources += [(native,'native-production'),(reader,'independent-a2'),(prior,'independent-a1'),(base/'s08-calibration-grid-report-normal-a2/extracted/native-v2/native','source-primary')]
 for top in ('Classic','Branch'):
  audit=audit_run_manifest(reader/'native-cli'/top/'run-manifest.json');assert audit['full_grid_model_binding_verified']
  audits.append({'scope':top+' owned CLI calibration','audit':audit})
  normal=load(base/'s08-calibration-worker-report-normal-a1/extracted/native-production'/(top+'-success')/'model.json')
  current=load(native/(top+'-success')/'model.json')
  comparison.append({'topology':top,'normal_model_revision':normal['model_revision'],'asan_model_revision':current['model_revision'],
      'model_revision_equal':normal['model_revision']==current['model_revision'],
      'threshold_equal':normal['source_candidate']['threshold']==current['source_candidate']['threshold'],
      'full_confirmation_observations_equal':normal['calibration_proof']['confirmation']['observations']==current['calibration_proof']['confirmation']['observations']})
files={}
for root,prefix in sources:
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini','.sh'):
   files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
encode=lambda value:(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
files['portable-run-audits.json']=encode(audits)
if comparison:files['normal-asan-comparison.json']=encode(comparison)
dest=Path('Reports/StructTrain/TimeLearner/s08-calibration-worker-controls-normal-a1');dest.mkdir(parents=True,exist_ok=False)
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
manifest={'kind':'timelearner_calibration_worker_normal_controls','schema_version':1,'flavor':'normal',
 'base_normal_bundle':'d663fd43601712cff1e203e0c1fa0ed2f8f443e7','native_root':'8aae62d7699df149ca8dcd810fadb17347452997','native_pulse':'a5671e96b517c5f71ffba54433484d768870f32e',
 'controls_reader_root':'29c15a6583315d887c00bb2d0cef5bb0f05a82bd','controls_tests':2,
 'provenance_reader_root':'4244160dd38e62f39fb46fb9ee5e5567d373c5b6','provenance_tests':11,
 'portable_audits':audits,'normal_asan_comparison':comparison,'source_training_outcome':'search_unresolved',
 'runtime_mapping_scope':'process launch executable mappings, not a complete late-plugin census',
 'counting_note':'Two worker controls and eleven provenance/runtime tests overlap other gates; not independent scientific retrains.',
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()} for n,d in sorted(files.items())],
 'full_experiment_pipeline_accepted':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_bytes(('# Production calibration worker: normal controls\n\n'
 'Two additional worker tests passed: actual one-model-tick interruption on both topologies restores the source and remains a diagnostic process_error/model_tick_budget_exhausted, and four native Console strict-input/mode rejections leave no output. Eleven independent tests passed: four actual portable run provenance checks (including fully rehashed wrong arguments/owned executable/missing executable mappings) and seven runtime/strict JSON regressions.\n\n'
 'The archive retains the actual bounded-stop run manifests, complete primary snapshots and observations, strict-input raw JSON/logs, native compiler/runtime evidence and exact additional build flags. RelWithDebInfo and linker flags are now captured. Original runtime manifests are never replaced: enhanced flags and four generated compilation database entries are separate receipts against the same executable hash. Normal metadata export initially failed because compile_commands.json was disabled; after the eleven tests passed, only CMake metadata export was enabled, without recompiling/rerunning the jobs or tests. Its original exit/log and explicit recovery receipt are preserved.\n\n'
 'The original six native Console jobs, both six-test readers and four owned CLI runs are in base normal bundle d663fd43601712cff1e203e0c1fa0ed2f8f443e7; this supplement avoids duplicating that archive.\n\n'
 'Runtime process mappings are an initial snapshot, not a complete census of future plugins. Source training remains search_unresolved. Full ConditionSpec, Train/export/evaluate queues, complete PostTune/physical matrix and scientific evaluations remain open. Scientific verdict is null.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'portable_runs_verified':len(audits),'comparison':comparison}))
PY
git add --sparse Reports/StructTrain/TimeLearner/s08-calibration-worker-controls-normal-a1
git commit -m 'Preserve normal worker bounded stop strict parser and exact runtime provenance evidence'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-worker-evidence-normal-a2 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
