set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-fixed-console-publish-normal-a1"
work="$base/source-fixed-console-evidence-normal-a1"
repo="$base/source-order-fixed-a1"
branch=codex/timelearner-native-posttune-fixed-console-evidence-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
for name in s08-native-posttune-fixed-console-normal-a1 s08-native-posttune-fixed-console-negative-normal-a1; do
 test "$(cat "$base/readbacks/$name/process-exit-status.txt")" = 0
done
git -C "$repo" worktree add --no-checkout -b "$branch" "$work" 2d6ab1a059005af30bc3d55a78c2192e6cbd9813 > "$out/checkout.log" 2>&1
git -C "$work" sparse-checkout init --cone
git -C "$work" sparse-checkout set Scripts
git -C "$work" -c submodule.recurse=false checkout >> "$out/checkout.log" 2>&1
cd "$work"
export BASE="$base" WORK="$work" PYTHONDONTWRITEBYTECODE=1
python3 -u - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,os,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_closure
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
base=Path(os.environ['BASE']);work=Path(os.environ['WORK']);files={}
src=base/'readbacks/s08-native-posttune-fixed-console-normal-a1'
controls=load(src/'runs/controls.json')['records'];assert len(controls)==6
for row in controls:
 assert audit_run_manifest(src/'runs'/row['name']/'run-manifest.json',post_tune=True)['run_evidence_consistent']
for name,folder in [('production-console',src),
 ('negative-controls',base/'readbacks/s08-native-posttune-fixed-console-negative-normal-a1')]:
 for p in sorted(folder.rglob('*')):
  if p.is_file():
   assert not p.is_symlink();files[name+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
closure=verify_packaged_run_closure(files)
target=work/'Reports/StructTrain/TimeLearner/s08-native-posttune-fixed-console-normal-a1';target.mkdir(parents=True)
archive=target/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mtime=0;tar.addfile(info,io.BytesIO(raw))
remaining={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
with tarfile.open(archive) as tar:
 for item in tar:
  assert item.isfile() and item.name in remaining
  assert hashlib.sha256(tar.extractfile(item).read()).hexdigest()==remaining.pop(item.name)
assert not remaining
write=lambda path,value:path.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
write(target/'manifest.json',{'kind':'production_fixed_posttune_normal_proof','schema_version':1,
 'source_root':'2d6ab1a059005af30bc3d55a78c2192e6cbd9813','source_pulse':'4fecae12116e64534d84d0275e934b101b74cec6',
 'owned_console_jobs':6,'controls':controls,'preflight_tests':3,'preflight_seconds':7.200,
 'owned_worker_tests':4,'owned_worker_seconds':42.897,'shared_legacy_python_proof_commit':'0c91982450dc143233c4b05e1e746a3330aa86f5',
 'negative_console_jobs':4,'negative_output_created':False,
 'legacy_and_v2_calibration_transaction_and_model_byte_exact':True,'asan_enabled':False,
 'packaged_run_closure':closure,'learner_dispatch_implemented':False,'normal_scoped_production_checked':True,
 'full_stage_8_accepted':False,'scientific_verdict':None,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in sorted(files.items())]})
(target/'README.md').write_bytes(b'# Production fixed-threshold PostTune: normal\n\nSource root 2d6ab1a059005af30bc3d55a78c2192e6cbd9813, PulseLib 4fecae12116e64534d84d0275e934b101b74cec6. Six genuine owned Console operations: legacy, explicit schema-2 calibrate and schema-2 fixed for Classic/Branch. Both fixed runs selected weights; Classic calibrated runs calibrated, Branch calibrated runs search_unresolved. Legacy and explicit v2 calibration transaction/model bytes match the original normal corpus exactly.\n\n3 preflight tests, 4 final owned-run worker tests and 4 malformed actual Console jobs passed. Shared Python regression on all 18 original portable runs is preserved in ASan proof commit 0c91982450dc143233c4b05e1e746a3330aa86f5. Malformed jobs exited 2 without native output. All six portable run snapshots, model and observation bytes preserved; internal artifact closure verified before staging. Normal build; no ASan.\n\nThis does not accept configured learner-property dispatch, the full physical/mode/frequency matrix or stage 8. No new scientific classification claim. See manifest and complete compressed receipts.\n')
inventory=target/'SHA256SUMS.json'
write(inventory,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.iterdir()) if p.is_file()})
print(stage_artifact_set(work,inventory.relative_to(work).as_posix(),hashlib.sha256(inventory.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'run_closure':closure}))
PY
git diff --cached --check
git -c user.name=Codex -c user.email=codex@openai.com commit -m "Preserve six production fixed/calibration PostTune normal runs and rejection gates" > "$out/commit.log" 2>&1
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"
