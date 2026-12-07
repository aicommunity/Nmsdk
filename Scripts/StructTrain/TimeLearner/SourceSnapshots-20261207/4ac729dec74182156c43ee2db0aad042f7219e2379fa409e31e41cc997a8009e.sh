set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-calibrated-normal-evidence-a1"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd "$base/source-calibrated-normal-evidence-a1"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
from Scripts.StructTrain.TimeLearner.calibrated_evidence import audit_calibrated_state
from Scripts.StructTrain.TimeLearner.recognition_metrics import score_recognition_evaluation
from Scripts.StructTrain.TimeLearner.tests.test_calibrated_evidence import frozen_measurement
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-calibrated-state-normal-a2'
previous=base/'s08-calibrated-state-normal-a1'
persist=base/'s08-calibration-persistence-normal-a1'
reader=base/'s08-calibrated-frozen-audit-normal-a2'
older_reader=base/'s08-calibrated-state-audit-normal-a1'
for p in (native,previous,persist,reader,older_reader):
 assert (p/'process-exit-status.txt').read_text().strip()=='0',str(p)
assert load(native/'validation.json')['native_cases']==2
assert load(previous/'validation.json')['native_cases']==2
assert load(persist/'validation.json')['native_cases']==2
r=load(reader/'validation.json');old=load(older_reader/'validation.json')
assert (r['tests'],r['errors'],r['failures'],r['skips'])==(9,0,0,0)
assert (old['tests'],old['errors'],old['failures'],old['skips'])==(5,0,0,0)
dest=Path('Reports/StructTrain/TimeLearner/s08-calibrated-normal-a2');dest.mkdir(parents=True,exist_ok=False)
files={}
def add(folder,prefix,recursive=True):
 for p in (folder.rglob('*') if recursive else folder.iterdir()):
  assert not p.is_symlink(),str(p)
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini'):
   files[prefix+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
add(native/'native','calibrated-native')
add(native,'native-gate',False)
add(previous/'native','previous-calibrated-native')
add(previous,'previous-native-gate',False)
add(persist/'native','persistence-native')
add(persist,'persistence-gate',False)
add(reader,'independent-nine',False)
add(older_reader,'older-independent-five',False)
encode=lambda value:(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
cases=[]
paths=sorted((native/'native').glob('*_calibrated_state.json'));assert len(paths)==2
for path in paths:
 model=load(path);base_name=path.name.removesuffix('_calibrated_state.json')
 source_path=path.with_name(base_name+'_learned_state.json')
 audit=audit_calibrated_state(model,load_case(source_path))
 spec,observations=frozen_measurement(path,model)
 score=score_recognition_evaluation(spec,observations,model)
 assert audit['calibration_evidence_consistent'] is True and score['validity']=='valid'
 spec_name=base_name+'_frozen_evaluation.json'
 files['calibrated-native/'+spec_name]=encode(spec)
 files['calibrated-native/'+base_name+'_calibrated_audit.json']=encode(audit)
 files['calibrated-native/'+base_name+'_frozen_metrics.json']=encode(score)
 cases.append({'model':'calibrated-native/'+path.name,'evaluation':'calibrated-native/'+spec_name,
               'source_solo':'calibrated-native/'+source_path.name,'model_revision':model['model_revision'],
               'calibration_protocol':model['calibration_proof']['specification']['protocol'],
               'counts':score['pooled_counts'],'by_reset_policy':score['by_reset_policy'],
               'statistical_independence_verified':False})
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
manifest={'kind':'timelearner_calibrated_normal_evidence_bundle','schema_version':1,
 'native_root':'0f53ab4ec420b921f766cbd78a7fd10d248b8a86','native_pulse':'ce7e81e002c802412ce50c1f2b2f76ffa7215b2a',
 'native_cases':2,'reader_root':'b22c15fec9038185b38c47e7889736e39ac30734','reader':r,
 'persistence_root':'158727b7275e3d3c702bdeb78f98f2d489a5d11f','persistence_cases':2,
 'previous_native_root':'fc36f38bdf2b204cb448ba6971425c4ec26890f1','previous_native_cases':2,'older_reader':old,
 'counting_note':'The nine-test reader includes the five earlier tests. Do not add them as fourteen unique tests; repeated deterministic controls are not independent scientific retraining.',
 'analysis_root':'b0c933b584c60e1dd9509a34d4d3d4a345a3a9a0','cases':cases,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())],
 'asan_accepted':False,'visual_cache_accepted':False,'production_transaction_accepted':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_text('# Calibrated native model: normal evidence\n\nTwo Classic/Branch N1 2000 Hz native cases passed on producer 0f53ab4ec420b921f766cbd78a7fd10d248b8a86 / PulseLib ce7e81e002c802412ce50c1f2b2f76ffa7215b2a. Nine independent checks passed on b22c15fec9038185b38c47e7889736e39ac30734. They include the earlier five tests, not fourteen unique tests. The separate two-case persistence gate also passed. The archive preserves both original and strengthened native snapshots, all source CSV, raw trials, models, proof, runtime/gate metadata and saved derived frozen evaluation specifications/metrics.\n\nExtract primary.tar.xz into a new directory, verifying manifest member hashes. Set TIMELEARNER_CALIBRATED_STATE_DIR to calibrated-native to rerun the declared nine-test reader. Each cases entry gives contained relative paths for CLI analyze --format calibrated-state --source-solo, analyze --format recognition-evaluation --model, and report --format recognition-evaluation --model. The saved design adapter repeats the same explicitly declared fixture patterns after native import with a distinct run ID. This is not held-out independent Test.\n\nCalibration was confirmed only on the declared reset-per-trial primary pair. Subsequent four-trial frozen metrics include both reset policies and are recomputed independently; calibration does not imply a positive robustness result. Models preserve candidate physics and source solo proof; they have no recognition training certificate. Numeric zero is not used as calibration status.\n\nFull visual reports are reproducible M40 cache; this bundle contains no bulk images/binaries. ASan, production grid selection/commit/rollback, complete PostTune/physical-profile matrix, independent Test and stage 8 remain open. Scientific verdict is null.\n')
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'files':len(files),'archive_bytes':archive.stat().st_size,'cases':cases}),flush=True)
PY
git add Reports/StructTrain/TimeLearner/s08-calibrated-normal-a2
git commit -m 'Preserve calibrated native models raw proofs and portable frozen evaluation data'
git -c push.recurseSubmodules=no push origin HEAD
git rev-parse HEAD
