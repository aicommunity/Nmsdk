set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-controller-n0-publish-normal-a1"
gate="$base/readbacks/s08-native-posttune-controller-n0-normal-a1"
src="$base/source-native-posttune-controller-n0-evidence-normal-a1"
repo="$base/source-native-posttune-console-evidence-normal-a2"
branch=codex/timelearner-native-posttune-controller-n0-evidence-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while test ! -f "$gate/process-exit-status.txt"; do sleep 10; done
test "$(cat "$gate/process-exit-status.txt")" = 0
test ! -e "$src"
git -C "$repo" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 4c497f41dae4c9dd3a2c52367ec4384c0d8dfad7 > "$out/checkout.log" 2>&1
git -C "$repo" -c submodule.recurse=false worktree add --no-checkout -b "$branch" "$src" 4c497f41dae4c9dd3a2c52367ec4384c0d8dfad7 >> "$out/checkout.log" 2>&1
git -C "$src" sparse-checkout init --cone
git -C "$src" sparse-checkout set Scripts
git -C "$src" -c submodule.recurse=false checkout "$branch"
cd "$src"
BASE="$base" python3 -u - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,os,tarfile,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
g=Path(os.environ['BASE'])/'readbacks/s08-native-posttune-controller-n0-normal-a1'
root=ET.parse(g/'native.xml').getroot()
assert int(root.attrib['tests'])==2
assert all(int(root.attrib.get(k,'0'))==0 for k in ['failures','errors','disabled'])
assert not root.findall('.//skipped')
reader=(g/'reader.log').read_text()
assert 'Ran 12 tests' in reader and reader.rstrip().endswith('OK')
records=[]
for p in sorted((g/'native').glob('*_post_tune_*.json')):
 r=json.loads(p.read_bytes())
 if r.get('kind')=='native_post_tune_transaction':
  records.append({'path':p.name,'mode':r['mode'],'metric':r['metric'],'status':r['status'],
   'reason':r['reason'],'source_restored':r['source_restored'],'candidates':len(r['candidates']),'transaction_sha256':r['sha256']})
assert len(records)==24
dest=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-controller-n0-normal-a1');dest.mkdir(parents=True,exist_ok=False)
files={}
for p in sorted(g.rglob('*')):
 assert not p.is_symlink()
 if p.is_file(): files[p.relative_to(g).as_posix()]=p.read_bytes()
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
manifest={'kind':'native_posttune_controller_n0_normal_bundle','schema_version':1,
 'native_source_root':'fe45166a132a97aefcd62318125604bb066b57ff','normalization':'N0',
 'native_tests':2,'native_seconds':float(root.attrib['time']),'reader_checks':12,
 'frequency':2000,'inputs':2,'topologies':['Classic','Branch'],
 'outcomes':dict(Counter(r['status'] for r in records)),'transactions':records,
 'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())],
 'full_visual_acceptance':False,'asan_n0_accepted':False,'full_stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_text('# Native PostTune: N0 normal scoped proof\n\n'
 'Two genuine native cases, Classic and Branch, N0/two inputs/2000 Hz. All 24 transaction controls and '
 'their primary observations/models are preserved. Twelve independent reader checks passed without skips. '
 'The shared actual full-matrix threshold proposal and fresh spiking confirmation are unchanged. '
 'This does not establish full topology/profile/frequency/dimension coverage, ASan N0, production N0 dispatch, '
 'eight-pattern classification or independent robustness. Source training outcomes are not upgraded by calibration.\n')
m=dest/'SHA256SUMS.json'
m.write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(stage_artifact_set(Path.cwd(),m.as_posix(),hashlib.sha256(m.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':(dest/'primary.tar.xz').stat().st_size,'outcomes':manifest['outcomes']}))
PY
git diff --cached --check
git commit -m 'Preserve real N0 Classic and Branch measured PostTune controls' > "$out/commit.log"
python3 - <<'PY' > "$out/verification.json"
import hashlib,json
from pathlib import Path
from Scripts.StructTrain.TimeLearner.publisher import verify_artifact_set,_git
m=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-controller-n0-normal-a1/SHA256SUMS.json')
print(json.dumps(verify_artifact_set(Path.cwd(),_git(Path.cwd(),'rev-parse','HEAD'),
 {'repository':'.','manifest':m.as_posix(),'manifest_sha256':hashlib.sha256(m.read_bytes()).hexdigest()})))
PY
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"

