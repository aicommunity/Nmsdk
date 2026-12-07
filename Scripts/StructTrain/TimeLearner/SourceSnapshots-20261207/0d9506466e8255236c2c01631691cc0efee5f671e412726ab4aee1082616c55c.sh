set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-probe-publish-normal-a1"
repo="$base/source-rdk-bool-evidence-normal-a2";work="$base/source-posttune-probe-proof-normal-a1"
branch=codex/posttune-probe-proof-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$base/readbacks/s08-native-posttune-probe-threshold-normal-a1/process-exit-status.txt")" = 0
test "$(cat "$base/readbacks/s08-native-posttune-probe-validation-normal-a1/process-exit-status.txt")" = 0
git -C "$repo" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 27f317d689fd7e3be73e279b491ae6c09a926699 > "$out/checkout.log" 2>&1
git -C "$repo" worktree add --no-checkout -b "$branch" "$work" FETCH_HEAD >> "$out/checkout.log" 2>&1
git -C "$work" sparse-checkout init --cone;git -C "$work" sparse-checkout set Scripts
git -C "$work" -c submodule.recurse=false checkout >> "$out/checkout.log" 2>&1
cd "$work";export BASE="$base" OUT="$out" WORK="$work" PYTHONDONTWRITEBYTECODE=1
python3 -u - <<'PY' > "$out/package.log" 2>&1
from pathlib import Path
import hashlib,io,json,os,subprocess,tarfile
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_closure
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
base=Path(os.environ['BASE']);work=Path(os.environ['WORK']);files={}
def include(folder,prefix):
 assert folder.is_dir()
 for p in sorted(folder.rglob('*')):
  if p.is_file():
   assert not p.is_symlink();key=prefix+'/'+p.relative_to(folder).as_posix();raw=p.read_bytes()
   if key in files:assert files[key]==raw
   files[key]=raw
native=base/'readbacks/s08-native-posttune-probe-threshold-normal-a1'
console=base/'readbacks/s08-native-posttune-probe-console-normal-a1'
validation=base/'readbacks/s08-native-posttune-probe-validation-normal-a1'
include(native,'native-execution');include(console,'console-execution');include(validation,'corrected-control-audit')
for name in ['s02-static-cache-dedup-elder-20261031-a3','s02-static-cache-dedup-elder-20261031-a4','s02-static-cache-prune-elder-20261031-a1']:
 include(base/'readbacks'/name,'cache-cleanup/'+name)
corpus=base/'readbacks/s08-native-posttune-fixed-normal-a2/baseline-source'
paths=[corpus/'controls.json',*sorted(corpus.glob('*/input/job.json'))];assert len(paths)==19
for p in paths:files['original-jobs/'+p.relative_to(corpus).as_posix()]=p.read_bytes()
closure=verify_packaged_run_closure(files);assert closure['run_snapshots_verified']==10
# Compare actual previous fixed native records to the published original proof.
commit='655af8a4ee7e132ef7754181398bd6b709cd9392'
prefix='Reports/StructTrain/TimeLearner/s08-native-posttune-fixed-normal-a2/'
blob=lambda n:subprocess.check_output(['git','show',commit+':'+prefix+n])
manifest=json.loads(blob('manifest.json'));raw=blob('primary.tar.xz')
assert hashlib.sha256(raw).hexdigest()==manifest['archive_sha256']
prior={}
with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
 for member in tar:
  if member.isfile() and Path(member.name).name.endswith(('_transaction.json','_roundtrip.json')):
   name=Path(member.name).name
   if '_fixed_' not in name:continue
   assert name not in prior;prior[name]=tar.extractfile(member).read()
current={p.name:p.read_bytes() for p in (native/'native').glob('*_fixed_*.json')}
assert len(current)==10
for name,raw in current.items():assert prior[name]==raw
compatibility={'original_commit':commit,'fixed_native_records_byte_exact':10,'scientific_verdict':None}
files['compatibility.json']=(json.dumps(compatibility,indent=2)+'\n').encode()
target=work/'Reports/StructTrain/TimeLearner/s08-native-posttune-probe-normal-a1';target.mkdir(parents=True)
archive=target/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mtime=0;tar.addfile(info,io.BytesIO(raw))
expected={n:hashlib.sha256(r).hexdigest() for n,r in files.items()}
with tarfile.open(archive) as tar:
 for m in tar:
  assert m.isfile() and m.name in expected
  assert hashlib.sha256(tar.extractfile(m).read()).hexdigest()==expected.pop(m.name)
assert not expected
write=lambda p,v:p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
write(target/'manifest.json',{'kind':'native_post_tune_explicit_probe_threshold_proof','schema_version':1,'build':'normal',
 'native_source_root':'800ca40e81f38c2adc2f9e9bcfc84978e12a4072','native_pulse':'09f72c78295b1244303658c6b58f60f741796c52',
 'production_source_root':'6787071ffb102dceb00d476f913b25f4cd025380','production_pulse':'56707d7e9d93d01f91c0e14bd6bcf5d788744b28',
 'native_gate':json.loads((native/'native-validation.json').read_bytes()),
 'codec_gate':json.loads((console/'native-validation.json').read_bytes()),'reader_gate':json.loads((console/'reader-validation.json').read_bytes()),
 'control_audit':json.loads((validation/'controls/validation.json').read_bytes()),'compatibility':compatibility,'packaged_run_closure':closure,
 'configured_phase_dispatch_implemented':False,'full_stage_8_accepted':False,'scientific_verdict':None,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(r),'sha256':hashlib.sha256(r).hexdigest()} for n,r in sorted(files.items())]})
(target/'README.md').write_bytes(b'# Separate weight-probe and final recognition thresholds: normal\n\n20/20 native cases (126.287 s), 5/5 codec cases (0.755 s), 10/10 reader checks (86.943 s), no skips. Eight actual owned Console runs and four malformed-type invocations were re-audited by the maintained production control auditor. Legacy and schema-3 null controls preserve original transaction/model bytes. All ten previous fixed native JSON records are byte-exact against original normal Git proof. Explicit measurement threshold 2 differs from preserved final threshold 1; fixed selection requires fresh complete final-model responses and never implies target detection. Calibrated-probe results refer to the two-pattern calibration design, not independent Test or full training convergence.\n\nThe original Console runner ended with status 1 because it incorrectly prescribed Branch SearchUnresolved; the actual Branch calibrated-probe run was valid/calibrated. Its failed runner is preserved. The corrected auditor reuses all eight completed runs without rerunning simulations and checks actual conditions, artifact closure and A/B invariants. Full source snapshots for all eight runs and two original fixture runs are included, plus all 18 original job declarations and rebuildable static-cache cleanup receipts. Cleanup preserved scientific primaries and every checked executable. Configured learner phase dispatch and complete stage 8 remain open. Actual native test and Console runtimes were captured before owned invocations; no full mapped-file lifetime attestation or scientific PASS is inferred.\n')
inventory=target/'SHA256SUMS.json';write(inventory,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.iterdir()) if p.is_file()})
print(stage_artifact_set(work,inventory.relative_to(work).as_posix(),hashlib.sha256(inventory.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'run_closure':closure}))
PY
git diff --cached --check
git -c user.name=Codex -c user.email=codex@openai.com commit -m "Preserve independent weight probe threshold normal native and production evidence" > "$out/commit.log" 2>&1
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"
