set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-threshold-full-normal-a1"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1029166 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-threshold-proposal-audit-normal-a1/process-exit-status.txt")" = 0
cd "$base/source-threshold-full-evidence-a1"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_evidence import load
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-threshold-potential-normal-a3'
audit=base/'s08-threshold-proposal-audit-normal-a1'
links=base/'s08-threshold-proposal-links-normal-a1'
n=load(native/'native-validation.json');a=load(audit/'validation.json');l=load(links/'validation.json')
assert (n['tests'],n['errors'],n['failures'],n['skips'])==(16,0,0,0)
assert (a['tests'],a['errors'],a['failures'],a['skips'])==(29,0,0,0)
assert (l['tests'],l['errors'],l['failures'],l['skips'])==(8,0,0,0)
assert (native/'process-exit-status.txt').read_text().strip()=='0'
dest=Path('Reports/StructTrain/TimeLearner/s08-threshold-full-normal-a1');dest.mkdir(parents=True,exist_ok=False)
files={}
def add(folder,prefix,recursive=True):
 iterator=folder.rglob('*') if recursive else folder.iterdir()
 for p in iterator:
  assert not p.is_symlink(),str(p)
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini'):
   files[prefix+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
add(native/'legacy-native','legacy-native')
add(native,'native-gate',False)
add(audit,'independent-audit',False)
add(links,'proposal-link-audit',False)
failures=[]
for name,folder,reason in (
 ('candidate-a1','s08-threshold-candidate-normal-a1','relative LTZone path rejected before fbc1b4630f486a94ea3c5172bcc7dd2aaa3baeff'),
 ('potential-a1','s08-threshold-potential-normal-a1','fixed 10000-tick fixture wait truncated the 20 kHz dispersed foil'),
 ('potential-launch-a2','s08-threshold-potential-normal-a2','abbreviated SHA was rejected by Git fetch before build or native execution')):
 path=base/folder
 assert path.is_dir(),str(path)
 add(path,'failed-attempts/'+name)
 failures.append({'attempt':name,'reason':reason,'accepted':False})
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0
  tar.addfile(info,io.BytesIO(data))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
manifest={'kind':'timelearner_threshold_normal_native_gate_bundle','schema_version':1,
 'native_root':'2f773b934e6285655875b024fdc6e2f6aff3efd9','native_pulse':'7f177359e7664da3243ece9404e07508cb2dfdc2',
 'gate':n,'independent_29':a,'independent_8':l,
 'counting_note':'29 and 8 are execution counts on two reader revisions; seven proposal tests overlap. Do not add them as 37 unique tests.',
 'separate_potential_primary_bundle':'../s08-threshold-potential-normal-a3/primary.tar.xz',
 'failed_attempts':failures,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())],
 'asan_accepted':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_text('# Threshold normal native gate\n\nAll 16 declared native cases passed on Elder; 29 independent checks passed with reader 2528cf27d89ab1b8c0646deb2e3f79f756435aa9.\nThe separately recorded eight proposal/link checks use reader 6b03832182e281d6d1c7534a84ba7b300035ec75. Seven tests overlap; these are not 37 unique tests.\nNative producer root 2f773b934e6285655875b024fdc6e2f6aff3efd9 / PulseLib 7f177359e7664da3243ece9404e07508cb2dfdc2.\n\nprimary.tar.xz preserves all legacy-native primary data, complete gate metadata and the three failed/launch attempts with their raw diagnostics.\nThe four potential-case primary files remain in ../s08-threshold-potential-normal-a3/primary.tar.xz and are not duplicated for this successful attempt.\nExtract both into separate new directories and set TIMELEARNER_THRESHOLD_CANDIDATE_DIR to legacy-native and TIMELEARNER_THRESHOLD_POTENTIAL_DIR to native respectively before running the declared reader tests.\nAll archive member sizes/hashes are listed in manifest.json. Failed attempts remain failed and never contribute to acceptance.\nFull ASan acceptance, all-mode PostTune/calibration commit/rollback, complete visual caches and stage 8 remain open. Scientific verdict is null.\n')
sums={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}
(dest/'SHA256SUMS.json').write_bytes(encode(sums))
print(json.dumps({'archive_bytes':archive.stat().st_size,'files':len(files),'gate':n,'independent_29':a,'independent_8':l}),flush=True)
PY
git add Reports/StructTrain/TimeLearner/s08-threshold-full-normal-a1
git commit -m 'Preserve complete normal threshold gate and failed-attempt diagnostics'
git -c push.recurseSubmodules=no push origin HEAD
git rev-parse HEAD
