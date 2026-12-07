set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s09-native-live-training-worker-publish-normal-a1
reader=/home/user/timelearner-refactor/readbacks/s09-native-live-training-worker-reader-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while test ! -f "$reader/process-exit-status.txt";do kill -0 2266608;sleep 10;done
test "$(cat "$reader/process-exit-status.txt")" = 0
python3 - <<'PY'
from pathlib import Path
import json
p=Path('/home/user/timelearner-refactor/readbacks/s09-native-live-training-worker-publish-normal-a1/prior-publication-attempt.json')
p.write_text(json.dumps({'kind':'retained_publication_gate_failure','schema_version':1,'status':'failed',
 'reason':'unknown_packaged_run_manifest','component':'artifact_bundle.verify_packaged_run_closure',
 'scope':'initial production14 packaging attempt rejected pipeline manifests before creating an archive',
 'numeric_execution_changed':False,'failure_preserved':True},indent=2)+'\n')
PY
set -euo pipefail
cd /home/user/timelearner-refactor/source-live-training-worker-reader-normal-a1
python3 - <<'PY'
from pathlib import Path
import hashlib,io,json,tarfile
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_closure
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
base=Path('/home/user/timelearner-refactor');r=base/'readbacks';good=r/'s09-native-live-training-worker-normal-a2'
assert (good/'process-exit-status.txt').read_text().strip()=='0'
load=lambda p:json.loads(p.read_text())
v=load(good/'validation.json');assert v['operations']==14 and v['tests']==3 and v['codec_tests']==1 and not any(v[k] for k in ('failures','errors','skipped'))
checked=load(r/'s09-native-live-training-worker-reader-normal-a1/validation.json');assert checked['tests']==4 and checked['operations_audited']==14
assert not any(checked[k] for k in ('failures','errors','skipped'))
files={}
for name in ('s09-native-live-training-worker-normal-a1','s09-native-live-training-worker-normal-a2','s09-native-live-training-worker-reader-normal-a1'):
 for p in sorted((r/name).rglob('*')):
  if p.is_file():assert not p.is_symlink();files[name+'/'+p.relative_to(r/name).as_posix()]=p.read_bytes()
files['prior-publication-attempt.json']=(r/'s09-native-live-training-worker-publish-normal-a1/prior-publication-attempt.json').read_bytes()
closure=verify_packaged_run_closure(files);assert closure['run_snapshots_verified']==14
index=load(good/'corpus/index.json');outcomes=[];metrics=[]
for row in index['records']:
 folder=good/'corpus/runs'/row['name'];e=load(folder/'native/execution.json')
 if row['operation']=='evaluate':
  m=load(folder/'run-manifest.json')['analysis']['metrics']
  assert m['pooled_counts']=={'TP':0,'FP':0,'FN':1,'TN':1,'targets':1,'foils':1,'target_trials_with_outside_spikes':0,'accuracy':.5,'target_hit_rate':0.,'foil_response_rate':0.}
  metrics.append({'name':row['name'],'model_revision':m['model_revision'],'pooled_counts':m['pooled_counts'],'criterion':m['criterion']})
 elif e['schema_version']==2:
  live=load(folder/'native/finalization.json')
  outcomes.append({'name':row['name'],'training_outcome':e['training_outcome'],'completed_boundary':e['completed_boundary'],
   'execution':e['execution'],'finalization_status':e['finalization_status'],'recognition_available':e['recognition_available'],
   'post_tune_status':live['post_tune'].get('status'),'source_restored':live['post_tune'].get('source_restored')})
target=Path('Reports/StructTrain/TimeLearner/s09-native-live-training-worker-normal-a2');target.mkdir(parents=True)
archive=target/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  member=tarfile.TarInfo(name);member.size=len(raw);member.mtime=0;tar.addfile(member,io.BytesIO(raw))
expected={n:hashlib.sha256(raw).hexdigest() for n,raw in files.items()}
with tarfile.open(archive) as tar:
 for member in tar:assert hashlib.sha256(tar.extractfile(member).read()).hexdigest()==expected.pop(member.name)
assert not expected
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
write(target/'manifest.json',{'kind':'native_live_training_worker_proof','schema_version':1,'build':'normal',
 'source_root':'9d8da9af3079a91f512d13f4dd005b96063dc3c8','source_pulse':'019e5d17aa1d2dcc551dc71a32a85c383953c71a',
 'validation':v,'complete_reader':checked,'reader_root':'07e172610eb480c90f1d70d27c6e7eb2c5f918a8','portable_run_closure':closure,'outcomes':outcomes,'frozen_same_matrix_metrics':metrics,
 'initial_bundle_kind_rejection_preserved':True,'initial_codec_directory_failure_preserved':True,'verified_duplicate_cleanup_receipt_included':True,
 'codec_profile_design_dependency_proof_commit':'1af3cc9e155d1ce94c18afd08f7cd0900176b26a',
 'actual_cold_live_runs':4,'frozen_same_matrix_evaluations':4,'partial_schema2_controls':4,'legacy_schema1_controls':2,
 'malformed_packaged_controls':5,'malformed_run_controls':16,'malformed_plan_controls':24,'native_codec_malformed_controls':32,
 'temporal_report_acceptance_complete':False,'independent_scientific_test':False,'full_stage_8_accepted':False,'scientific_verdict':None,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())]})
(target/'README.md').write_bytes(('Production cold Train with declared live finalization: normal scoped proof\n\n'
'Actual Console production schema2 performs cold Train, captures its immutable Solo boundary before import, and delegates conversion/PostTune/fixed or grid calibration to the learner and native scheduler. Four full runs cover Classic/Branch and CalculateMode0/1, followed by four separately invoked frozen same-matrix evaluations using each genuine new Train source. Four schema2 partial controls preserve stopped evidence and export no recognition model. Two schema1 one-tick controls retain their historical nonzero/unverified process-manifest semantics, with explicit independent native stopped-state audits. All14 operations completed their declared acceptance expectations.\n\n'
'One actual native codec test passed over four persisted designs and32 malformed declarations. The original three production reader checks passed without skips (58.514s; whole corpus+checks337.735s). The maintained four-check follow-up adds all14 archived run closures and five malformed archive controls, retaining the original checks: all14 portable runs,16 re-signed source/outcome/phase-clock/recognition corruption controls,24 malformed plan controls. Source Train outcome, phase outcome, process/native execution and recognition availability are separate. Owned phase receipts bind every tick from entry through the full production execution clock; removal of the final phase tick is rejected. Typed nonzero schema2 diagnostics retain process_error while allowing their structured partial evidence to be audited.\n\n'
'Every full Train remains SearchUnresolved. Fixed cases select weights; grid cases restore the source model after unresolved search. All four real frozen target/foil pairs haveTP0/FP0/FN1/TN1: silence is a target miss, not successful classification. The two-pattern same-matrix controls do not reproduce or invalidate August eight-pattern observations. Full original stage8, independent evaluation and complete mode/profile/frequency/dimension matrix remain open. Temporal report acceptance is pending.\n\n'
'The initial packaging gate rejected pipeline-run manifests because it only supported calibration/PostTune kinds; this rejection is retained separately. The common verifier now supports pipeline manifests and requires null imported source for cold Train, while export/evaluate retain their real source package requirement. The first standalone codec attempt failed because its output directory was absent; XML/process/exit status are retained, and no production training was run in that attempt. A per-file cleanup receipt records only old unpacked JSON duplicates verified against a published lossless Git archive and the fully rechecked M40 mirror; unique primary and active runtime were preserved. Restoring the old unpacked reader corpus requires its archived members. Codec profile/design dependencies remain available in prior proof1af3cc9e155d1ce94c18afd08f7cd0900176b26a; production job inputs embed their complete profile archives and declared designs.\n').encode())
write(target/'SHA256SUMS.json',{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in target.iterdir() if p.is_file()})
inventory=target/'SHA256SUMS.json';print(stage_artifact_set(Path.cwd(),inventory.as_posix(),hashlib.sha256(inventory.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'raw_bytes':sum(len(raw) for raw in files.values()),'archive_bytes':archive.stat().st_size,'closure':closure}))
PY
git diff --cached --check
git -c gc.auto=0 -c user.name=Codex -c user.email=codex@openai.com commit -m 'Preserve real production cold Train finalization, frozen evaluations and partial schema compatibility'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD:refs/heads/codex/native-live-training-worker-proof-normal-a2
git rev-parse HEAD
