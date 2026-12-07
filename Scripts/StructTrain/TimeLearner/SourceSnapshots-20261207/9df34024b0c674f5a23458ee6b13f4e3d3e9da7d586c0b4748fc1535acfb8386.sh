set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-phase-lifecycle-publish-normal-a1"
src="$base/readbacks/s08-native-phase-lifecycle-interrupt-normal-a1"
repo="$base/source-order-fixed-a1";work="$base/source-phase-lifecycle-evidence-normal-a1"
branch=codex/timelearner-native-phase-lifecycle-evidence-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$src/process-exit-status.txt")" = 0
git -C "$repo" worktree add --no-checkout -b "$branch" "$work" ba33ee20e14f6716dac289ed698790c374e0bfea > "$out/checkout.log" 2>&1
git -C "$work" sparse-checkout init --cone
git -C "$work" sparse-checkout set Scripts
git -C "$work" -c submodule.recurse=false checkout >> "$out/checkout.log" 2>&1
cd "$work"
export BASE="$base" OUT="$out" SRC="$src" WORK="$work" PYTHONDONTWRITEBYTECODE=1
python3 -u - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,os,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_closure
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
base=Path(os.environ['BASE']);src=Path(os.environ['SRC']);work=Path(os.environ['WORK']);files={}
for p in sorted(src.rglob('*')):
 if p.is_file():
  assert not p.is_symlink();files['execution/'+p.relative_to(src).as_posix()]=p.read_bytes()
# Preserve the whole job-declaration corpus and complete portable source runs.
# Do not include the intentionally partial historical baseline run manifests.
baseline=base/'readbacks/s08-native-posttune-fixed-normal-a2/baseline-source'
paths=[baseline/'controls.json',*sorted(baseline.glob('*/input/job.json'))]
assert len(paths)==19
for p in paths:files['fixtures/'+p.relative_to(baseline).as_posix()]=p.read_bytes()
runs=base/'readbacks/s08-native-posttune-fixed-console-normal-a1/runs'
for name in ['Classic-auto_metric','Branch-synthetic']:
 folder=runs/(name+'-legacy')
 assert audit_run_manifest(folder/'run-manifest.json',post_tune=True)['run_evidence_consistent']
 for p in sorted(folder.rglob('*')):
  if not p.is_file():continue
  key='fixtures/'+name+'/'+p.relative_to(folder).as_posix();raw=p.read_bytes()
  if key in files:assert files[key]==raw
  files[key]=raw
closure=verify_packaged_run_closure(files)
native=json.loads((src/'native-validation.json').read_bytes())
target=work/'Reports/StructTrain/TimeLearner/s08-native-phase-lifecycle-interrupt-normal-a1'
target.mkdir(parents=True)
archive=target/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mtime=0;tar.addfile(info,io.BytesIO(raw))
expected={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
with tarfile.open(archive) as tar:
 for member in tar:
  assert member.isfile() and member.name in expected
  assert hashlib.sha256(tar.extractfile(member).read()).hexdigest()==expected.pop(member.name)
assert not expected
write=lambda path,value:path.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
write(target/'manifest.json',{'kind':'native_phase_lifecycle_interruption_proof','schema_version':1,
 'source_root':'ba33ee20e14f6716dac289ed698790c374e0bfea','source_pulse':'979aea478c42e29367e6f61e5f7e7df6ab0d0da5',
 'build':'normal','native_suites':native['suites'],'reader_tests':8,'reader_seconds':53.229,
 'lifecycle_hook_installed':False,'configured_phase_dispatch_implemented':False,'full_stage_8_accepted':False,
 'scientific_verdict':None,'packaged_run_closure':closure,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in sorted(files.items())]})
(target/'README.md').write_bytes(b'# Native lifecycle interruption: normal\n\nSource root ba33ee20e14f6716dac289ed698790c374e0bfea / PulseLib 979aea478c42e29367e6f61e5f7e7df6ab0d0da5. Sixteen real-component Classic/Branch cases passed: explicit detach before Reset/Default/native teardown, including already-started child calibration. Twelve prior fixed/codec regressions and eight independent reader checks passed without skips. The final reader includes three new interruption checks and five existing fixed-state checks.\n\nInterruptOwnerLifecycle only records RecoveryRequired and diagnostic history, without owner reads, trial cancellation, model import or rollback. Native assertions verify unchanged owner package/lifecycle/readiness and still-owned pending trial before teardown; late Advance/Cancel/Report/destruction remain inert after native model teardown. This is a tested detach API, not installed learner hooks or configured phase dispatch. Source restoration and scientific success are not inferred.\n\nAll raw native reports, regressions, build/runtime receipts, original 18 job declarations and two complete portable source runs preserved. Internal run-closure and all member bytes verified before staging. Full visual acceptance and the complete stage 8 remain open.\n')
inventory=target/'SHA256SUMS.json'
write(inventory,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.iterdir()) if p.is_file()})
print(stage_artifact_set(work,inventory.relative_to(work).as_posix(),hashlib.sha256(inventory.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'run_closure':closure}))
PY
git diff --cached --check
git -c user.name=Codex -c user.email=codex@openai.com commit -m "Preserve native lifecycle interruption normal controls and complete source fixtures" > "$out/commit.log" 2>&1
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"
