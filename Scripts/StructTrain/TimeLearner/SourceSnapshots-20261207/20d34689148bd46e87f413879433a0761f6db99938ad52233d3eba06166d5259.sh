set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-threshold-json-owner-evidence-normal-a1"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1200464 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-threshold-json-owner-normal-a1/process-exit-status.txt")" = 0
cd "$base/source-threshold-json-owner-evidence-normal-a1"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
from Scripts.StructTrain.TimeLearner.threshold_candidate_evidence import audit_threshold_candidate
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-threshold-json-owner-normal-a1'
baseline=base/'s08-threshold-json-roundtrip-baseline-normal-a1'
for root in (native,baseline):assert (root/'process-exit-status.txt').read_text().strip()=='0'
gate=load(native/'validation.json');assert (gate['native_cases'],gate['python_tests'],gate['errors'],gate['failures'],gate['skips'])==(6,6,0,0,0)
assert load(baseline/'validation.json')['native_cases']==2
audits=[]
for root in (native,baseline):
 paths=sorted((root/'native').glob('*_numeric_domain_*_candidate.json'))
 assert len(paths)==(12 if root==native else 6)
 for path in paths:
  name=path.name.split('_numeric_domain_',1)[0]
  audit=audit_threshold_candidate(load(path),load_case(root/'native'/(name+'_learned_state.json')))
  assert audit['threshold_derivation_verified'] is True
  audits.append({'gate':root.name,'path':path.name,'audit':audit})
dest=Path('Reports/StructTrain/TimeLearner/s08-threshold-json-owner-normal-a1')
dest.mkdir(parents=True,exist_ok=False)
files={}
for root,prefix in ((native,'native-gate'),(baseline,'baseline-gate')):
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini'):
   files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
files['independent-signed-audit.json']=encode(audits)
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
manifest={'kind':'timelearner_threshold_json_owner_normal_bundle','schema_version':1,
 'native_root':'8cfd72eb17c8b762eea590afa6018dfa363f932a','native_pulse':'dd7cd4fd9982682403bc7799e61c0527f7d461d2',
 'native_cases':6,'reader_tests':6,'gate':gate,
 'baseline_root':'b82fb74f15353b1bafd3a1df09334860ad4ad12b','baseline_pulse':'b7d4ae3480d90de9d1d6e2ef926625008bcad15e','baseline_cases':2,
 'counting_note':'Baseline cases overlap the six final cases; eighteen package audits are data checks, not eighteen independent training experiments.',
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()} for n,d in sorted(files.items())],
 'negative_zero_defect_observed':False,'asan_accepted':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_bytes(('# Native threshold JSON roundtrip and Qt 5 owner lifetime\n\n'
 'Elder: six native cases and six independent reader tests passed on root 8cfd72eb17c8b762eea590afa6018dfa363f932a / PulseLib dd7cd4fd9982682403bc7799e61c0527f7d461d2. The fixture serializes/parses each finite-domain candidate before native import, including negative zero. The reader checks complete legacy/new control sets, source primary CSV and the sole permitted physical edit. Eighteen additional package audits cover the baseline and final data; these are not independent training repetitions.\n\n'
 'The baseline two-case gate passed too: a signed-zero serialization defect was not observed. The code correction addresses a separate Qt 5 C++ lifetime violation: auto retained QJsonValueRef into a destroyed temporary calibration object in the owner importer. An owning QJsonValue now survives that expression. Passing baseline tests do not make the dangling reference valid; no sanitizer-detected crash is claimed.\n\n'
 'The lossless archive includes source models/CSV, raw observations, native XML/logs, before/after runtime manifests, reader evidence, and a receipt for deduplication of twenty inactive static-library caches. Every cache replacement was hash-verified and hardlinked to a surviving byte-identical file; no primary data were deleted. Binary caches and bulk plots are excluded.\n\n'
 'ASan for this revision is a separate pending gate. Full calibration grid execution, PostTune transaction, independent Test, the complete mode/profile matrix and stage 8 remain open. Scientific verdict is null.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'members':len(files),'bytes':archive.stat().st_size,'audited_packages':len(audits)}))
PY
git add Reports/StructTrain/TimeLearner/s08-threshold-json-owner-normal-a1
git commit -m 'Preserve native serialized threshold and Qt5 owner import gate evidence'
git -c push.recurseSubmodules=no push origin HEAD
git rev-parse HEAD
