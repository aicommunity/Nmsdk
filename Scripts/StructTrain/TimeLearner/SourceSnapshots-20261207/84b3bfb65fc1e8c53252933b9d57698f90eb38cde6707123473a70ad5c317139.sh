set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s08-calibration-ownership-evidence-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1267115 2>/dev/null;do sleep 10;done
test "$(cat /home/user/timelearner-refactor/readbacks/s08-calibration-ownership-audit-normal-a2/process-exit-status.txt)" = 0
cd /home/user/timelearner-refactor/source-calibration-ownership-evidence-normal-a1
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile,xml.etree.ElementTree as E
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_evidence import load
base=Path('/home/user/timelearner-refactor/readbacks')
fixed=base/'s08-calibration-ownership-fixed-normal-a1'
reader=base/'s08-calibration-ownership-audit-normal-a2'
old_reader=base/'s08-calibration-ownership-audit-normal-a1'
assert (fixed/'process-exit-status.txt').read_text().strip()=='0'
assert (reader/'process-exit-status.txt').read_text().strip()=='0'
validation=load(reader/'validation.json')
assert (validation['tests'],validation['failures'],validation['errors'],validation['skips'])==(4,0,0,0)
assert load(fixed/'validation.json')['native_cases']==8
native=E.parse(fixed/'native.xml').getroot()
assert len(list(native.iter('testcase')))==8 and not list(native.iter('failure')) and not list(native.iter('error')) and not list(native.iter('skipped'))
files={}
for root,prefix in ((fixed,'fixed-native'),(reader,'independent-reader-a2'),(old_reader,'reader-a1-diagnostic'),(base/'s08-calibration-grid-normal-a2/native','source-primary')):
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini','.sh'):
   files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
baseline=None
if 'normal'=='normal':
 root=base/'s08-calibration-ownership-baseline-normal-a1'
 assert (root/'process-exit-status.txt').read_text().strip()=='1'
 xml=E.parse(root/'native.xml').getroot()
 assert len(list(xml.iter('testcase')))==6 and len(list(xml.iter('failure')))>=6
 assert all(list(c.iter('failure')) for c in xml.iter('testcase'))
 baseline={'root':'e2a1293768bbd09af2c6ce040b76d6670dbfc79b','pulse':'b167d7ad83c63d165378e9a3cbcac6ae65d17fc4','expected_failing_cases':6,'scientific_verdict':None}
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini','.sh'):
   files['reproduced-baseline/'+p.relative_to(root).as_posix()]=p.read_bytes()
dest=Path('Reports/StructTrain/TimeLearner/s08-calibration-ownership-normal-a1');dest.mkdir(parents=True,exist_ok=False)
encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
manifest={'kind':'timelearner_native_calibration_ownership_bundle','schema_version':1,
 'flavor':'normal','native_root':'0b89622a25785cbe1055721832da55933cb4988c',
 'native_pulse':'fad7aed8c6ae9e32dea79001eec55c49904ff4d7',
 'native_cases':8,'reader_root':'322b118fc376be121b072673dd48c38d25fe0765','reader':validation,
 'reproduced_baseline':baseline,'source_training_outcome':'search_unresolved',
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()} for n,d in sorted(files.items())],
 'full_mode_profile_matrix_accepted':False,'production_worker_accepted':False,'stage_8_accepted':False,
 'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_bytes(('# Native calibration ownership: normal\n\n'
 'Eight native Classic/Branch controls passed on real saved models: preserving a foreign result, detecting an externally consumed own result, detecting identical-package recognition-context replacement without owner Build/Reset (the previous context token is deliberately retained), and normal full-grid calibration. Four independent checks bind all saved packages and complete observations to the primary training data and production evidence readers. Advance does not calculate the model or move its clock.\n\n'
 'The normal bundle also preserves six failing baseline controls that reproduced all three ownership defects on both owners. The reader-a1 duration-field error is retained; reader-a2 compares declared duration to the actual observation window without another native run. Baseline failures and the reader error are not sanitizer findings.\n\n'
 'Lossless primary archive includes source models/CSV, raw observations, successful transactions, diagnostic partial states, native XML/logs, runtime receipts and reader logs. No full figure cache or binaries are stored. Source training remains search_unresolved. The calibrated controls contain two patterns and do not establish independent evaluation, August replay, converged training or full mode/profile acceptance. Stage 8 and the overall goal remain open. Scientific verdict is null.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size}))
PY
git add Reports/StructTrain/TimeLearner/s08-calibration-ownership-normal-a1
git commit -m 'Preserve normal native calibration ownership controls and primary observations'
git -c push.recurseSubmodules=no push origin HEAD
test "$(git ls-remote origin refs/heads/codex/timelearner-ownership-evidence-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
