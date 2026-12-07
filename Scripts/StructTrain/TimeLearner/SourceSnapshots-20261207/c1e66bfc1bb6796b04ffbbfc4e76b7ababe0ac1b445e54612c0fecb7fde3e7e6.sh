set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s08-posttune-observation-baseline-publish-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd /home/user/timelearner-refactor/source-posttune-baseline-evidence-normal-a1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile,xml.etree.ElementTree as E
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks');root=base/'s08-posttune-observation-baseline-normal-a1'
assert (root/'process-exit-status.txt').read_text().strip()=='0'
v=json.loads((root/'validation.json').read_bytes());assert v['tests']==8 and len(v['failed'])==6 and v['native_returncode']==1
assert json.loads((root/'runtime-after.json').read_bytes())['verified'] is True
cases=list(E.parse(root/'native.xml').getroot().iter('testcase'));assert len(cases)==8
files={}
sources=[(root,'baseline-native')]
sources.extend([(base/'s02-runtime-duplicate-cleanup-a2','cleanup-failed-inventory'),(base/'s02-runtime-duplicate-cleanup-a3','cleanup-verified-duplicates')])
for source,prefix in sources:
 for p in sorted(source.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.xml','.log','.txt','.sh','.csv'):
   files[prefix+'/'+p.relative_to(source).as_posix()]=p.read_bytes()
dest=Path('Reports/StructTrain/TimeLearner/s08-posttune-observation-baseline-normal-a1');dest.mkdir(parents=True,exist_ok=False)
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for n,b in sorted(files.items()):
  info=tarfile.TarInfo(n);info.size=len(b);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(b))
encode=lambda o:(json.dumps(o,indent=2,allow_nan=False)+'\n').encode()
(dest/'manifest.json').write_bytes(encode({'kind':'legacy_posttune_inference_failure_reproduction','schema_version':1,'validation':v,
 'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in sorted(files.items())],
 'baseline_accepted_as_passing_tests':False,'scientific_verdict':None}))
(dest/'README.md').write_bytes(('# TL-037 baseline failure reproduction: normal\n\n'
 'Eight actual native-component fault-injection cases produce six expected failures: stale public Result, stale same-cardinality sample evidence, and missing foil accepted as zero (both Classic and Branch). Two pre-existing NaN controls pass. Native process returns 1; supervisor 0 only verifies this expected failure set and is not an eight-case PASS. Missing foil produces incorrect Success and mid=0.25. Source root d8e2ad16d79d1309aef88887b5e9c388539542a4 / PulseLib ded4b558af46bb2caa07587d1dce81cba2da7c11. ASan, where used, has leak detection disabled.\n\n'
 'Primary diagnostic JSON, complete JUnit failures, source closure, build and runtime records are lossless. These fault-injection controls write real typed component outputs and call the production observation tracker; no model ticks or fabricated physical CSV are claimed. They do not invalidate historical August observations. The physical free-run fixture and fix acceptance are separate gates.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
git add --sparse Reports/StructTrain/TimeLearner/s08-posttune-observation-baseline-normal-a1
git commit -m 'Preserve normal actual TL-037 stale inference and missing foil baseline failures'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-posttune-baseline-evidence-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
