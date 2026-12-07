set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-candidates-publish-normal-a2"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
src="$base/source-posttune-fixed-evidence-normal-a1"
test "$(cat "$base/readbacks/s08-native-posttune-candidates-normal-a2/process-exit-status.txt")" = 0
test -z "$(git -C "$src" status --porcelain --untracked-files=no --ignore-submodules=all)"
git -C "$src" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git c6410eecc67cdc27aa5d6c05ef40f81a174a4916 > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false switch -c codex/timelearner-native-posttune-candidates-evidence-normal-a2 c6410eecc67cdc27aa5d6c05ef40f81a174a4916 >> "$out/checkout.log" 2>&1
cd "$src"
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile,xml.etree.ElementTree as E
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks')
p=base/'s08-native-posttune-candidates-normal-a2';v=json.loads((p/'validation.json').read_bytes())
assert v['native']=={'tests':5,'failures':0,'errors':0,'skips':0}
assert v['regressions']=={'tests':4,'failures':0,'errors':0,'skips':0}
assert json.loads((p/'runtime-after.json').read_bytes())['verified'] is True
reader=(p/'reader.log').read_text();assert 'Ran 8 tests' in reader and reader.endswith('OK\n')
failed=base/'s08-native-posttune-candidates-normal-a1'
assert (failed/'process-exit-status.txt').read_text().strip()=='1'
r=E.parse(failed/'native.xml').getroot(); failures=[q for q in r.iter('testcase') if q.find('failure') is not None]
assert {q.attrib['name'] for q in failures}=={'ClassicN0','BranchN0','ClassicN1'}
assert all(len(q.findall('failure'))==1 and 'factor' in q.find('failure').attrib['message'] for q in failures)
files={}
for root,prefix in [(p,'accepted-a2'),(failed,'incorrect-test-expectation-a1')]:
 for f in sorted(root.rglob('*')):
  assert not f.is_symlink()
  if f.is_file() and f.suffix in ('.json','.csv','.xml','.log','.txt','.sh'):
   files[prefix+'/'+f.relative_to(root).as_posix()]=f.read_bytes()
dest=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-candidates-normal-a2');dest.mkdir(parents=True,exist_ok=False)
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for n,raw in sorted(files.items()):
  info=tarfile.TarInfo(n);info.size=len(raw);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
(dest/'manifest.json').write_bytes(encode({'kind':'native_posttune_candidates_primary_bundle','schema_version':1,
 'validation':v,'independent_tests':8,'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())],
 'all_visual_reports_accepted':False,'full_stage_8_accepted':False,'scientific_verdict':None}))
(dest/'README.md').write_text('# Native PostTune immutable candidates, normal A2\n\nRoot 149a1af0aea88b523871a4e3f6a72fc0bf217c2b with PulseLib de51a21: five native cases, four legacy conversion regression cases, eight independent reader checks pass. Four real Classic/Branch N0/N1 training controls at 2000 Hz export all five candidate modes (20 archives), verify native import/idempotence/clipping and source/claim corruption refusal. CanonRmin additionally has two imported graphs with complete paired soma/input CSV transport. All candidates remain unmeasured/unconfirmed with no recognition certificate. Training outcome is retained, never upgraded by conversion.\n\nInitial A1 root 8ff51ae2f used a wrong shared test expectation: the Branch N1 scaling factor was demanded from three identity-conversion cases. Three failures are preserved, not reported as algorithm defects; the corrected A2 restricts the assertion to the actual historical conversion mode. Core code did not change. ASan, production Console controls, waveform visual acceptance and the complete PostTune search/commit/calibration controller remain separate gates. No scientific verdict is claimed.\n')
(dest/'SHA256SUMS.json').write_bytes(encode({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in dest.iterdir() if f.is_file()}))
print(len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
test "$(git ls-remote https://github.com/aicommunity/Nmsdk-PulseLib.git refs/heads/codex/timelearner-native-posttune | cut -f1)" = "$(git ls-tree HEAD Libraries/Nmsdk-PulseLib | awk '{print $3}')"
git add --sparse Reports/StructTrain/TimeLearner/s08-native-posttune-candidates-normal-a2
git commit -m 'Preserve all five native PostTune candidate modes normal integration and independent evidence checks'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-native-posttune-candidates-evidence-normal-a2 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
