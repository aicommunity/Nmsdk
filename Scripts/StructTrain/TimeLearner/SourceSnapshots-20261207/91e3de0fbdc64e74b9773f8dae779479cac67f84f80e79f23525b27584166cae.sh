set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-threshold-signed-full-evidence-normal-a2"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd "$base/source-threshold-signed-full-evidence-normal-a2"
export PYTHONDONTWRITEBYTECODE=1
while kill -0 1153193 2>/dev/null; do sleep 15; done
while kill -0 1123977 2>/dev/null; do sleep 15; done
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-threshold-signed-full-normal-a1'
audit=base/'s08-threshold-signed-full-audit-normal-a2'
load=lambda p:json.loads(p.read_text())
n=load(native/'native-validation.json');a=load(audit/'validation.json')
assert (n['tests'],n['errors'],n['failures'],n['skips'])==(16,0,0,0)
assert (a['tests'],a['errors'],a['failures'],a['skips'])==(35,0,0,0)
for folder in (native,audit):
 assert (folder/'process-exit-status.txt').read_text().strip()=='0'
assessments=list(native.rglob('*_calibration_assessment.json'))
proposals=[json.loads(p.read_text()) for p in (native/'native').glob('*_threshold_proposal.json') if not p.name.endswith('_signed_bounds_threshold_proposal.json')]
assert len(proposals)==4
assert len(assessments)==48+4*sum(p['threshold'] is not None for p in proposals),len(assessments)
dest=Path('Reports/StructTrain/TimeLearner/s08-threshold-signed-full-normal-a1');dest.mkdir(parents=True,exist_ok=False)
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
failed=base/'s08-threshold-signed-full-audit-normal-a1'
assert (failed/'process-exit-status.txt').read_text().strip()!='0'
add(failed,'failed-reader-a1',False)
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0
  tar.addfile(info,io.BytesIO(data))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
manifest={'kind':'timelearner_native_response_assessment_gate_bundle','schema_version':1,
 'native_root':'0afbf97c4ba9df4591eebe9a41fb916e02d1903e','native_pulse':'479084f4c35d61f60ef9b37eb0da246bc8dec87a',
 'reader_root':'d5c74bad03f46cc66d5b1271ea923f05bce5c0b5','gate':n,'independent_audit':a,'native_assessment_count':len(assessments),
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())],
 'signed_threshold_v2_tested':True,'asan_accepted':False,'calibrated_state_committed':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_text('# Native response assessment: normal gate\n\nNative producer root 0afbf97c4ba9df4591eebe9a41fb916e02d1903e / PulseLib 479084f4c35d61f60ef9b37eb0da246bc8dec87a. Independent reader d5c74bad03f46cc66d5b1271ea923f05bce5c0b5 explicitly checks base and additional signed-domain proposals.\n\nAll 16 native cases and 35 independent Python tests passed on Elder without skips/errors/failures. The lossless archive contains all actual potential and legacy observations, source CSV, models, all declared native assessments, including valid NoGap cases without invented proposal phases and runtime/gate/readback metadata. The first reader attempt is retained under failed-reader-a1: its broad filename glob treated the four additional signed-bound records as unexpected base cases. That failed attempt is not a PASS. It does not contain executable binaries or generated image caches.\n\nExtract primary.tar.xz into a new directory. Set TIMELEARNER_THRESHOLD_CANDIDATE_DIR to legacy-native and TIMELEARNER_THRESHOLD_POTENTIAL_DIR to potential-native; run the candidate, calibration, proposal and native calibration evidence test modules at the reader revision. Manifest records every member size and SHA256.\n\nThis snapshot includes the signed-threshold v2 implementation. Later calibrated-state export/import and frozen scorer changes are not tested by this native snapshot. ASan acceptance, final native calibrated-state commit/export, full visual cache and stage 8 remain open. Scientific verdict is null.\n')
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'files':len(files),'archive_bytes':archive.stat().st_size,'native_assessments':len(assessments)}),flush=True)
PY
git add Reports/StructTrain/TimeLearner/s08-threshold-signed-full-normal-a1
git commit -m 'Preserve native response assessment normal gate with complete primary data'
git -c push.recurseSubmodules=no push origin HEAD
git rev-parse HEAD
