set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-threshold-contract-evidence-normal-a1"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd "$base/source-threshold-contract-evidence-normal-a1"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-threshold-contract-normal-a2';failed=base/'s08-threshold-contract-normal-a1'
v=json.loads((native/'validation.json').read_text())
assert (v['native_cases'],v['python_tests'],v['errors'],v['failures'],v['skips'])==(6,6,0,0,0)
assert (native/'process-exit-status.txt').read_text().strip()=='0'
assert (failed/'process-exit-status.txt').read_text().strip()!='0'
assert len(list((native/'native').glob('*_numeric_domain_*_candidate.json')))==8
assert len(list((native/'native').glob('*_legacy_v1_candidate.json')))==4
dest=Path('Reports/StructTrain/TimeLearner/s08-threshold-contract-normal-a2');dest.mkdir(parents=True,exist_ok=False)
files={}
for folder,prefix in ((native,'successful-attempt'),(failed,'failed-attempt')):
 for p in folder.rglob('*'):
  assert not p.is_symlink(),str(p)
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini'):
   files[prefix+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0
  tar.addfile(info,io.BytesIO(data))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
manifest={'kind':'timelearner_signed_threshold_contract_gate_bundle','schema_version':1,
 'native_root':'0afbf97c4ba9df4591eebe9a41fb916e02d1903e','native_pulse':'479084f4c35d61f60ef9b37eb0da246bc8dec87a',
 'bin':'5e9d37841398ae6a714f9d9248ecf8e052f6e8da','gate':v,
 'failed_attempt':{'root':'88b48711a51dbcdb079d2386bac9d699885cb533','pulse':'dd353680407e903b7dcb0b1e55dda9eacc17fcef',
 'accepted':False,'reasons':['dangling QJsonValueRef after temporary owner expires','unregistered generator class name used instead of storage image']},
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())],
 'asan_accepted':False,'calibrated_state_committed':False,'full_visual_cache_accepted':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_text('# Signed native threshold contract: normal gate\n\nProducer and reader root 0afbf97c4ba9df4591eebe9a41fb916e02d1903e / PulseLib 479084f4c35d61f60ef9b37eb0da246bc8dec87a / Bin 5e9d37841398ae6a714f9d9248ecf8e052f6e8da.\n\nAll six native and six independent Python checks passed on Elder without skips/errors/failures. Scope: actual stock-image implementation/defaults, isolated native IaF signed-voltage crossing, Classic/Branch N1 at 2000 Hz, eight zero/negative candidate roundtrips, four legacy v1 roundtrips and two signed-bound proposals derived from actual frames. This is not full IaF structural training or all-profile acceptance.\n\nThe lossless archive preserves source CSV, learned/candidate states, raw trials, observations and gate/runtime/readback metadata. It also retains the failed preceding attempt with its real diagnostics; it does not contribute a PASS. Every member size/hash is recorded in manifest.json.\n\nExtract into a new directory and set TIMELEARNER_THRESHOLD_CONTRACT_DIR to successful-attempt/native before running Scripts.StructTrain.TimeLearner.tests.test_threshold_contract_evidence at the recorded revision. Full plots remain reproducible cache rather than bulk Git images.\n\nASan, complete visual cache, final calibrated-state commit/export and stage 8 remain open. Scientific verdict is null.\n')
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'files':len(files),'archive_bytes':archive.stat().st_size,'gate':v}),flush=True)
PY
git add Reports/StructTrain/TimeLearner/s08-threshold-contract-normal-a2
git commit -m 'Preserve signed threshold normal gate and failed attempt diagnostics'
git -c push.recurseSubmodules=no push origin HEAD
git rev-parse HEAD
