set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s04-uninitialized-bool-publish-normal-a2"
src="$base/readbacks/s04-uninitialized-bool-fixed-normal-a3"
repo="$base/source-order-fixed-a1"
work="$base/source-rdk-bool-evidence-normal-a2"
branch=codex/rdk-bool-evidence-normal-a2
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$src/process-exit-status.txt")" = 0
git -C "$repo" fetch https://github.com/aicommunity/Nmsdk.git f302feaf46283f3bb10b8ae2146de1ebb63e7fc5 > "$out/checkout.log" 2>&1
git -C "$repo" worktree add --no-checkout -b "$branch" "$work" FETCH_HEAD >> "$out/checkout.log" 2>&1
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
def include(folder,prefix):
 assert folder.is_dir()
 for p in sorted(folder.rglob('*')):
  if p.is_file():
   assert not p.is_symlink();key=prefix+'/'+p.relative_to(folder).as_posix();raw=p.read_bytes()
   if key in files:assert files[key]==raw
   files[key]=raw
include(src,'execution')
include(base/'readbacks/s04-uninitialized-bool-fixed-normal-a1','superseded/fixture-error-a1')
include(base/'readbacks/s04-uninitialized-bool-fixed-normal-a2','superseded/preflight-a2')
include(base/'readbacks/s02-static-cache-dedup-elder-20261031-a2','cache-cleanup')
baseline=base/'readbacks/s08-native-posttune-fixed-normal-a2/baseline-source'
paths=[baseline/'controls.json',*sorted(baseline.glob('*/input/job.json'))];assert len(paths)==19
for p in paths:files['fixtures/'+p.relative_to(baseline).as_posix()]=p.read_bytes()
runs=base/'readbacks/s08-native-posttune-fixed-console-normal-a1/runs'
for name in ['Classic-auto_metric','Branch-synthetic']:
 folder=runs/(name+'-legacy')
 assert audit_run_manifest(folder/'run-manifest.json',post_tune=True)['run_evidence_consistent']
 include(folder,'fixtures/'+name)
closure=verify_packaged_run_closure(files)
validation=json.loads((src/'fixed-validation.json').read_bytes())
assert validation['native_tests']==15
target=work/'Reports/StructTrain/TimeLearner/s04-uninitialized-bool-fixed-normal-a3';target.mkdir(parents=True)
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
write=lambda p,v:p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
write(target/'manifest.json',{'kind':'rdk_uninitialized_boolean_contract_proof','schema_version':1,
 'source_root':'0fca58516941184549fb08ea23fa973e2ebdd30c','source_rdk':'6084bfa703ebbe0d85d2a588dfe8f79c74cd1144',
 'build':'normal','validation':validation,'packaged_run_closure':closure,'full_stage_4_accepted':False,
 'scientific_verdict':None,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(r),'sha256':hashlib.sha256(r).hexdigest()} for n,r in sorted(files.items())]})
(target/'README.md').write_bytes(b'# Rdk uninitialized Calculate: normal\n\nFifteen native tests passed without skips (8.373 s). Active uninitialized Calculate returns true without implicit initialization, callbacks or child calculation; initialized parent/child each calculate once. Activity setter Reset is observed separately. Actual test executable runtime is captured before/after the owned production process invocation; mapped files are captured, not full lifetime attestation. Includes raw failures from the superseded fixture and preflight attempts, complete source fixtures, and separately verified duplicate static archive cleanup receipt. Negative original-Rdk reproduction is a separate ASan control. This addresses the lifecycle boolean contract, not training convergence or complete stage 4 acceptance.\n')
inventory=target/'SHA256SUMS.json';write(inventory,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.iterdir()) if p.is_file()})
print(stage_artifact_set(work,inventory.relative_to(work).as_posix(),hashlib.sha256(inventory.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'run_closure':closure}))
PY
git diff --cached --check
git -c user.name=Codex -c user.email=codex@openai.com commit -m "Preserve Rdk boolean lifecycle normal native evidence" > "$out/commit.log" 2>&1
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"
