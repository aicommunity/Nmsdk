set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-finalization-clock-publish-normal-a1"
repo="$base/source-rdk-bool-evidence-normal-a2"
work="$base/source-finalization-clock-proof-normal-a1"
branch=codex/finalization-clock-proof-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
git -C "$repo" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git eb58ac90344ca6ecc8a0952998e1702aa6879808 > "$out/checkout.log" 2>&1
git -C "$repo" worktree add --no-checkout -b "$branch" "$work" eb58ac90344ca6ecc8a0952998e1702aa6879808 >> "$out/checkout.log" 2>&1
git -C "$work" sparse-checkout init --cone
git -C "$work" sparse-checkout set Scripts
git -C "$work" -c submodule.recurse=false checkout >> "$out/checkout.log" 2>&1
cd "$work";export BASE="$base" WORK="$work" VARIANT=normal PYTHONDONTWRITEBYTECODE=1
python3 -u - <<'PY' > "$out/package.log" 2>&1

from pathlib import Path
import hashlib,io,json,os,subprocess,tarfile
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_closure
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
base=Path(os.environ['BASE']);work=Path(os.environ['WORK']);variant=os.environ['VARIANT'];files={}
def include(folder,prefix):
 assert folder.is_dir()
 for p in sorted(folder.rglob('*')):
  if p.is_file():
   assert not p.is_symlink();files[prefix+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
names=[f's08-native-finalization-ownership-{variant}-a3',f's08-native-finalization-ownership-reader-{variant}-'+('a4' if variant=='normal' else 'a2')]
if variant=='asan':names+=['s08-native-finalization-ownership-asan-a1','s08-native-finalization-ownership-reader-asan-a1']
for name in names:
 folder=base/'readbacks'/name
 assert (folder/'process-exit-status.txt').read_text().strip()=='0'
 include(folder,name)
if variant=='asan':include(base/'readbacks/s08-native-finalization-ownership-asan-a2','superseded-before-checkout-a2')
prior=f'Reports/StructTrain/TimeLearner/s08-native-posttune-probe-{variant}-a1/'
blob=lambda name:subprocess.check_output(['git','show','HEAD:'+prior+name])
raw=blob('primary.tar.xz');assert hashlib.sha256(raw).hexdigest()==json.loads(blob('manifest.json'))['archive_sha256']
with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
 for member in tar:
  for source in ('Classic-auto_metric','Branch-synthetic'):
   prefix='console-execution/fixtures/'+source+'/'
   if member.isfile() and member.name.startswith(prefix):
    files['original-fixtures/'+source+'/'+member.name[len(prefix):]]=tar.extractfile(member).read()
closure=verify_packaged_run_closure(files);assert closure['run_snapshots_verified']==2 and closure['artifact_entries_verified']==84
native=json.loads((base/f'readbacks/s08-native-finalization-ownership-{variant}-a3/native-validation.json').read_bytes())
assert native['native_tests']==45 and ('TimeLearnerNativeLifecycle','FreshJobsResetEnvironmentClockAtEmptyBoundary') in [tuple(x) for x in native['test_names']]
reader=json.loads((base/f'readbacks/s08-native-finalization-ownership-reader-{variant}-'+('a4' if variant=='normal' else 'a2')+'/validation.json').read_bytes()) if False else json.loads((base/'readbacks'/names[1]/'validation.json').read_bytes())
assert reader['tests']==2 and len(reader['cases'])==4 and not any(reader[k] for k in ('failures','errors','skipped'))
label='s08-native-finalization-ownership-'+variant+('-a2' if variant=='normal' else '-a1')
target=work/'Reports/StructTrain/TimeLearner'/label;target.mkdir(parents=True);archive=target/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for n,r in sorted(files.items()):
  info=tarfile.TarInfo(n);info.size=len(r);info.mtime=0;tar.addfile(info,io.BytesIO(r))
expected={n:hashlib.sha256(r).hexdigest() for n,r in files.items()}
with tarfile.open(archive) as tar:
 for member in tar:assert member.isfile() and hashlib.sha256(tar.extractfile(member).read()).hexdigest()==expected.pop(member.name)
assert not expected
def write(p,value):p.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
write(target/'manifest.json',{'kind':'native_finalization_clock_isolated_proof','schema_version':1,'build':variant,
 'native_root':'87e36a376afe513c0355c468ba7eb8afa3829219','native_pulse':'aca4b33be50a03796f486578be794fe014b6e739',
 'reader_root':'8e3e6678664c2940063879b2dd6257e16ad76aa5','native_gate':native,'reader_gate':reader,'source_closure':closure,
 'configured_phase_dispatch_implemented':False,'full_stage_8_accepted':False,'scientific_verdict':None,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(r),'sha256':hashlib.sha256(r).hexdigest()} for n,r in sorted(files.items())]})
text=('# Clock-isolated native jobs and managed finalization: '+variant+'\n\n'
 '45/45 native tests, no skips: actual two-job Environment clock isolation, both topologies and CalculateMode 0/1 connected requests, native capture, codec, fixed PostTune and separate-threshold regressions. Two independent reader tests audit four actual managed transactions and twenty corrupt controls against original training summaries, packets and CSVs. Two complete original portable source runs / 84 artifacts are included.\n\n'
 'Fresh standalone jobs reset Environment through its native lifecycle after DestroyModel and before CreateModel. This changes the accidentally inherited absolute origin of old combined test runs; full byte/scientific equivalence to those earlier records is not asserted. Original records and detailed differences remain in the preceding normal proof. Reset is at the empty job boundary, not between trials or during active calculations.\n\n'
 'The original Train outcome remains search_unresolved. Weight selection is not successful training or recognition; full stage 8, configured automatic phase dispatch and the scientific mode matrix remain open. These are genuine component tests, not independent training repetitions. Runtime snapshots and owned invocation records do not attest full mapped-file lifetime.\n')
if variant=='asan':text+='\nThe earlier 44-case ASan run and its reader are retained. The intermediate 18-case queued job was superseded before source checkout/runtime creation; its receipt is included. Leak checking was disabled.\n'
(target/'README.md').write_bytes(text.encode())
inventory=target/'SHA256SUMS.json';write(inventory,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.iterdir()) if p.is_file()})
print(stage_artifact_set(work,inventory.relative_to(work).as_posix(),hashlib.sha256(inventory.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'source_closure':closure,'native_seconds':native['native_seconds'],'reader_seconds':reader['seconds']}))

PY
git diff --cached --check
git -c user.name=Codex -c user.email=codex@openai.com commit -m "Preserve normal clock-isolated managed finalization and original source evidence" > "$out/commit.log" 2>&1
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"
