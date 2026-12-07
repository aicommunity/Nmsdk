set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s08-posttune-observation-fixed-publish-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd /home/user/timelearner-refactor/source-posttune-fixed-evidence-normal-a1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks');files={};validations={}
sources=[('s08-posttune-observation-fixed-normal-a2','fixed-native'),('s08-posttune-observation-reader-normal-a1','independent-reader'),('s08-posttune-observation-fixed-normal-a1','cancelled-fixture-a1')]
for name,prefix in sources:
 source=base/name;assert (source/'process-exit-status.txt').read_text().strip()==('1' if prefix=='cancelled-fixture-a1' else '0')
 if (source/'validation.json').exists():validations[prefix]=json.loads((source/'validation.json').read_bytes())
 for p in sorted(source.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.sh'):
   files[prefix+'/'+p.relative_to(source).as_posix()]=p.read_bytes()
assert validations['fixed-native']['tests']==12 and not validations['fixed-native']['failed']
r=validations['independent-reader'];assert (r['tests'],r['errors'],r['failures'],r['skips'])==(5,0,0,0)
assert json.loads((base/sources[0][0]/'runtime-after.json').read_bytes())['verified'] is True
dest=Path('Reports/StructTrain/TimeLearner/s08-posttune-observation-fixed-normal-a2');dest.mkdir(parents=True,exist_ok=False)
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
(dest/'manifest.json').write_bytes(encode({'kind':'legacy_posttune_observation_fixed_native_bundle','schema_version':1,
 'validation':validations,'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())],
 'full_regression_gate_accepted':False,'all_visual_reports_accepted':False,'scientific_verdict':None}))
(dest/'README.md').write_bytes(('# TL-037 corrected native observation gate: normal A2\n\n'
 'Root e3fe53408b861b49c0e0ddc6c3de9acc548a9e54 / PulseLib 39810a760103d2e5d5a5b9e6ae6575290522b20c: 12/12 actual cases pass, 220.780 seconds. Eight fault-injection regressions include stale Result, stale same-cardinality sample states, absent foil and NaN. Four real legacy-scheduler physical free-runs cover Classic/Branch at 2000/20000 Hz with all soma/input samples and two patterns each. Independent primary reader: 5/5, 4.165 seconds, without skips. Model settling or a V2 calibration certificate is not inferred. Source legacy result can remain BestEffort.\n\n'
 'The cancelled A1 incorrectly built a NativeTrainingOwned physical fixture and bypassed legacy ACalculate; full 49-case A1 is not accepted. Its partial logs, precise owned-process cancellation receipt and diagnostics are retained. A2 uses actual legacy construction and asserts native ownership is absent. No production fix was relaxed to make the fixture pass.\n\n'
 'All physical CSV, complete metadata, JUnit, class/profile readbacks, source closure and immutable runtime/build records are lossless. The additional 37 regressions and ASan acceptance are tracked separately; no stage is declared complete here. Full-scale figures are generated in M40 cache from these primaries; only selected figures and metadata belong in Git.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
git add --sparse Reports/StructTrain/TimeLearner/s08-posttune-observation-fixed-normal-a2
git commit -m 'Preserve normal TL-037 twelve native cases physical traces and independent primary audit'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-posttune-fixed-evidence-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
