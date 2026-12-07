set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-fixed-publish-normal-a1"
gate="$base/readbacks/s08-native-posttune-fixed-normal-a2"
repo="$base/source-native-posttune-controller-n0-evidence-normal-a1"
src="$base/source-native-posttune-fixed-evidence-normal-a1"
branch=codex/timelearner-native-posttune-fixed-evidence-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$gate/process-exit-status.txt")" = 0
test ! -e "$src"
git -C "$repo" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 38cd68a022814782eff667bedd60bdfe9a6950bc > "$out/checkout.log" 2>&1
git -C "$repo" -c submodule.recurse=false worktree add --no-checkout -b "$branch" "$src" 38cd68a022814782eff667bedd60bdfe9a6950bc >> "$out/checkout.log" 2>&1
git -C "$src" sparse-checkout init --cone
git -C "$src" sparse-checkout set Scripts
git -C "$src" -c submodule.recurse=false checkout "$branch" >> "$out/checkout.log" 2>&1
cd "$src"
GATE="$gate" PYTHONDONTWRITEBYTECODE=1 python3 -u - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,os,tarfile,xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
g=Path(os.environ['GATE']);b=g.parent
validation=json.loads((g/'validation.json').read_bytes())
assert validation['codec_cases']==4 and validation['fixed_native_cases']==8
assert validation['actual_owned_console_ab_jobs']==2 and all(r['exact_transaction_and_model_bytes'] for r in validation['rows'])
xml=ET.parse(g/'native.xml').getroot();assert int(xml.attrib['tests'])==12 and not xml.findall('.//skipped')
assert all(int(xml.attrib.get(k,'0'))==0 for k in ['failures','errors','disabled'])
reader=b/'s08-native-posttune-fixed-reader-normal-a1'
assert (reader/'process-exit-status.txt').read_text().strip()=='0'
log=(reader/'reader.log').read_text();assert 'Ran 5 tests' in log and log.rstrip().endswith('OK')
assert (b/'s08-native-posttune-fixed-normal-a1/process-exit-status.txt').read_text().strip()=='2'
reports=[json.loads(p.read_bytes()) for p in (g/'native').glob('*_fixed_*_transaction.json')]
assert len(reports)==8 and Counter(r['status'] for r in reports)==Counter({'weights_selected':2,'budget_exhausted':2,'cancelled':2,'recovery_required':2})
d=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-fixed-normal-a2');d.mkdir(parents=True,exist_ok=False)
files={}
for folder,prefix in [(g,'native-fixed-a2'),(b/'s08-native-posttune-fixed-normal-a1','fixture-build-failure-a1'),
 (reader,'fixed-reader-a1'),(b/'s02-static-cache-dedup-elder-20261031-a1','cache-dedup-a1')]:
 for directory,dirs,names in os.walk(folder):
  dirs[:]=[name for name in dirs if name not in ['baseline-source','source']]
  for name in names:
   p=Path(directory)/name;assert not p.is_symlink()
   files[prefix+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
with tarfile.open(d/'primary.tar.xz','w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  row=tarfile.TarInfo(name);row.size=len(raw);row.mode=0o644;row.mtime=0;tar.addfile(row,io.BytesIO(raw))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
(d/'manifest.json').write_bytes(encode({'kind':'native_fixed_posttune_proof','schema_version':1,
 'native_source_root':'3d922ba2c3e433b15bdbe5d008036ec0a5e3191f','source_pulse':'03d1ea86a0a9f0d7b861adb62bf7798a9c1a1c59',
 'reader_source_root':'38cd68a022814782eff667bedd60bdfe9a6950bc',
 'original_source_commit':'3c1751f977b26a6d6a1d82065f34a44c456a1b41',
 'native_cases':12,'native_seconds':float(xml.attrib['time']),'codec_cases':4,'fixed_cases':8,'reader_checks':5,'reader_seconds':33.219,
 'original_production_jobs_decoded':18,'actual_owned_legacy_console_jobs':2,'exact_legacy_transaction_and_model_bytes':True,
 'outcomes':dict(Counter(r['status'] for r in reports)),
 'archive_sha256':hashlib.sha256((d/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in sorted(files.items())],
 'production_fixed_job_implemented':False,'learner_dispatch_implemented':False,'full_visual_acceptance':False,'full_stage_8_accepted':False,'scientific_verdict':None}))
(d/'README.md').write_bytes(('# Native fixed-threshold PostTune: scoped proof\n\n'
 'Root 3d922ba2 / PulseLib 03d1ea86 passed 12 native cases without skips (67.946 s): four controls-codec cases and eight actual Classic/Branch '
 'fixed-threshold selection, budget, cancel and Reset controls. Both selected models survived native import/Build/Init/Reset; '
 'all replayed stimulus and soma samples matched within native double-comparison precision. Explicit later calibration '
 'completed as calibrated for Classic and nonseparable for Branch; it was not performed during fixed selection. '
 'Five independent Python checks at 38cd68a0 passed in 33.219 s. The real silent targets remained FN (TP0/FP0/FN1/TN1); '
 'weights_selected never means recognition success, calibrated or training Exact.\n\n'
 'Two genuine legacy owned Console A/B jobs retained byte-identical transaction and final model output. Source job inputs '
 'and complete source primaries are also present in native-fixed-a2/runs. Eighteen golden job declarations for the codec '
 'are reproducible from original bundle 3c1751f9; duplicate baseline-source extractions are omitted here. '
 'The failed A1 compilation and corrected callback fixture are preserved; no native simulation ran in A1.\n\n'
 'Only N1/two inputs/2000 Hz controls are accepted. Production schema-2 jobs, configured learner phase dispatch, full physical matrix, '
 'ASan fixed mode and new visual reports remain open. A verified static-link-cache duplicate cleanup receipt is included; '
 'all runtime executable bytes and one static-cache copy per hash were retained.\n').encode())
m=d/'SHA256SUMS.json';m.write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir() if p.is_file()}))
print(stage_artifact_set(Path.cwd(),m.as_posix(),hashlib.sha256(m.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':(d/'primary.tar.xz').stat().st_size}))
PY
git diff --cached --check
git commit -m 'Preserve fixed-threshold PostTune, FN scoring and unchanged legacy Console evidence' > "$out/commit.log"
python3 - <<'PY' > "$out/verification.json"
import hashlib,json
from pathlib import Path
from Scripts.StructTrain.TimeLearner.publisher import verify_artifact_set,_git
m=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-fixed-normal-a2/SHA256SUMS.json')
print(json.dumps(verify_artifact_set(Path.cwd(),_git(Path.cwd(),'rev-parse','HEAD'),
 {'repository':'.','manifest':m.as_posix(),'manifest_sha256':hashlib.sha256(m.read_bytes()).hexdigest()})))
PY
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"

