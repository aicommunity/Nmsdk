set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-threshold-assessment-evidence-normal-a1"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd "$base/source-threshold-assessment-evidence-normal-a1"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-threshold-assessment-normal-a1'
audit=base/'s08-threshold-assessment-audit-normal-a1'
load=lambda p:json.loads(p.read_text())
n=load(native/'native-validation.json');a=load(audit/'validation.json')
assert (n['tests'],n['errors'],n['failures'],n['skips'])==(16,0,0,0)
assert (a['tests'],a['errors'],a['failures'],a['skips'])==(35,0,0,0)
for folder in (native,audit):
 assert (folder/'process-exit-status.txt').read_text().strip()=='0'
assessments=list(native.rglob('*_calibration_assessment.json'))
assert len(assessments)==64,len(assessments)
dest=Path('Reports/StructTrain/TimeLearner/s08-threshold-assessment-normal-a1');dest.mkdir(parents=True,exist_ok=False)
files={}
def add(folder,prefix,recursive=True):
 for p in (folder.rglob('*') if recursive else folder.iterdir()):
  assert not p.is_symlink(),str(p)
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini'):
   files[prefix+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
add(native/'native','potential-native')
add(native/'legacy-native','legacy-native')
add(native,'native-gate',False)
add(audit,'independent-audit',False)
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0
  tar.addfile(info,io.BytesIO(data))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
manifest={'kind':'timelearner_native_response_assessment_gate_bundle','schema_version':1,
 'native_root':'ad975bbeb5df18555d94329d3ee95f321921c171','native_pulse':'25cf6a5bfadc0ee72182cb924f1d0730cf6dc71b',
 'reader_root':'1ef44e2e6c5ce40339f9aeaa5e4426810e36844b','gate':n,'independent_audit':a,'native_assessment_count':64,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())],
 'signed_threshold_v2_tested':False,'asan_accepted':False,'calibrated_state_committed':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_text('# Native response assessment: normal gate\n\nProducer root ad975bbeb5df18555d94329d3ee95f321921c171 / PulseLib 25cf6a5bfadc0ee72182cb924f1d0730cf6dc71b; reader 1ef44e2e6c5ce40339f9aeaa5e4426810e36844b.\n\nAll 16 native cases and 35 independent Python tests passed on Elder without skips/errors/failures. The lossless archive contains all actual potential and legacy observations, source CSV, models, 64 native assessments and runtime/gate/readback metadata. It does not contain executable binaries or generated image caches.\n\nExtract primary.tar.xz into a new directory. Set TIMELEARNER_THRESHOLD_CANDIDATE_DIR to legacy-native and TIMELEARNER_THRESHOLD_POTENTIAL_DIR to potential-native; run the candidate, calibration, proposal and native calibration evidence test modules at the reader revision. Manifest records every member size and SHA256.\n\nThe later signed-threshold v2 changes are not tested by this snapshot. ASan acceptance, final native calibrated-state commit/export, full visual cache and stage 8 remain open. Scientific verdict is null.\n')
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'files':len(files),'archive_bytes':archive.stat().st_size,'native_assessments':len(assessments)}),flush=True)
PY
git add Reports/StructTrain/TimeLearner/s08-threshold-assessment-normal-a1
git commit -m 'Preserve native response assessment normal gate with complete primary data'
git -c push.recurseSubmodules=no push origin HEAD
git rev-parse HEAD
