set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-finalization-ownership-publish-normal-a1"
repo="$base/source-rdk-bool-evidence-normal-a2"
work="$base/source-finalization-ownership-proof-normal-a1"
branch=codex/finalization-ownership-proof-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
git -C "$repo" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 87e36a376afe513c0355c468ba7eb8afa3829219 > "$out/checkout.log" 2>&1
git -C "$repo" worktree add --no-checkout -b "$branch" "$work" 87e36a376afe513c0355c468ba7eb8afa3829219 >> "$out/checkout.log" 2>&1
git -C "$work" sparse-checkout init --cone
git -C "$work" sparse-checkout set Scripts
git -C "$work" -c submodule.recurse=false checkout >> "$out/checkout.log" 2>&1
cd "$work"
export BASE="$base" WORK="$work" PYTHONDONTWRITEBYTECODE=1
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
   assert not p.is_symlink();files[prefix+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
native1=base/'readbacks/s08-native-finalization-ownership-normal-a1'
native2=base/'readbacks/s08-native-finalization-ownership-normal-a2'
reader=base/'readbacks/s08-native-finalization-ownership-reader-normal-a3'
for p in (native1,native2,reader):assert (p/'process-exit-status.txt').read_text().strip()=='0'
for n,p in [('native-a1',native1),('native-a2',native2),('reader-a3',reader)]:include(p,n)
for attempt in (1,2):include(base/f'readbacks/s08-native-finalization-ownership-reader-normal-a{attempt}',f'failed-reader-a{attempt}')
compat=base/'readbacks/s08-native-finalization-ownership-compatibility-normal-a1';include(compat,'compatibility')
prior='Reports/StructTrain/TimeLearner/s08-native-posttune-probe-normal-a1/'
blob=lambda name:subprocess.check_output(['git','show','HEAD:'+prior+name])
raw=blob('primary.tar.xz');assert hashlib.sha256(raw).hexdigest()==json.loads(blob('manifest.json'))['archive_sha256']
with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
 for member in tar:
  for source in ('Classic-auto_metric','Branch-synthetic'):
   prefix='console-execution/fixtures/'+source+'/'
   if member.isfile() and member.name.startswith(prefix):
    files['original-fixtures/'+source+'/'+member.name[len(prefix):]]=tar.extractfile(member).read()
closure=verify_packaged_run_closure(files);assert closure['run_snapshots_verified']==2 and closure['artifact_entries_verified']==84
reader_report=json.loads((reader/'validation.json').read_bytes());assert reader_report['tests']==2 and len(reader_report['cases'])==4 and not any(reader_report[k] for k in ('failures','errors','skipped'))
target=work/'Reports/StructTrain/TimeLearner/s08-native-finalization-ownership-normal-a1'
target.mkdir(parents=True);archive=target/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for n,r in sorted(files.items()):
  info=tarfile.TarInfo(n);info.size=len(r);info.mtime=0;tar.addfile(info,io.BytesIO(r))
expected={n:hashlib.sha256(r).hexdigest() for n,r in files.items()}
with tarfile.open(archive) as tar:
 for member in tar:
  assert member.isfile() and hashlib.sha256(tar.extractfile(member).read()).hexdigest()==expected.pop(member.name)
assert not expected
def write(p,value):p.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
write(target/'manifest.json',{'kind':'native_finalization_ownership_proof','schema_version':1,'build':'normal',
 'native_a1_root':'c0496d2538054afd580fc46f00922144aabe630c','native_a1_pulse':'ec3d7b4fc01efec5bfd727b3057e86a66bb6a94b',
 'native_a2_root':'a05416971e7cfacb0166d68d2fb9bbc4152cc55f','native_a2_pulse':'aca4b33be50a03796f486578be794fe014b6e739',
 'reader_root':'8e3e6678664c2940063879b2dd6257e16ad76aa5','native_a1_gate':json.loads((native1/'native-validation.json').read_bytes()),
 'native_a2_gate':json.loads((native2/'native-validation.json').read_bytes()),'reader_gate':reader_report,'source_closure':closure,
 'frozen_compatibility':json.loads((compat/'validation.json').read_bytes()),
 'clock_isolation_fix_root':'87e36a376afe513c0355c468ba7eb8afa3829219','clock_isolation_fix_runtime_accepted':False,
 'configured_phase_dispatch_implemented':False,'full_stage_8_accepted':False,'scientific_verdict':None,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(r),'sha256':hashlib.sha256(r).hexdigest()} for n,r in sorted(files.items())]})
(target/'README.md').write_bytes(b'# Managed finalization request: normal primary proof\n\n44/44 native tests (191.796 s), then 18/18 tests with the early unsupported C-trim guard (68.693 s), no skips. Both topologies and CalculateMode 0/1 retain a real connected request through complete fixed PostTune with separate weight-measurement/final thresholds; external stop is detected without writing its provider. Ordinary frozen import retains its old control contract. Two independent reader tests pass (23.196 s), cover four actual transactions and twenty corrupt controls, and audit original Train summaries, packets and CSVs. The original Train outcome remains search_unresolved; weight selection is not convergence or recognition success. Two complete original portable source runs / 84 artifacts are preserved.\n\nFailed reader a1 incorrectly required replay CalculateMode to equal the saved training control; only modes 0 failed. The corrected reader preserves both values and permits only the declared post-import mode switch, with all other semantic source fields and training evidence unchanged. Reader a2 failed checkout before testing because FETCH_HEAD was looked up in the wrong worktree; a3 checks out the explicit SHA. Both failures are retained.\n\nSix of ten old fixed records are byte-exact. Four positive selection/roundtrip records differ, including absolute time shifted by three earlier lifecycle ticks; complete recursive differences are preserved. Do not claim full waveform or scientific equivalence from this comparison. It exposed the shared Environment clock surviving WithFreshModel. A separate production fix at root 87e36a376 uses native Environment.Reset at the empty boundary and adds a two-job isolation test; its runtime acceptance is pending and is not covered by this proof.\n\nASan acceptance, temporal reports for these new managed transactions, automatic configured phase dispatch and full stage 8 remain open. Runtime snapshots and owned invocation records are included; full mapped-file lifetime attestation is not claimed.\n')
inventory=target/'SHA256SUMS.json';write(inventory,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.iterdir()) if p.is_file()})
print(stage_artifact_set(work,inventory.relative_to(work).as_posix(),hashlib.sha256(inventory.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'source_closure':closure}))

PY
git diff --cached --check
git -c user.name=Codex -c user.email=codex@openai.com commit -m "Preserve normal managed finalization, independent lineage audit and clock leak evidence" > "$out/commit.log" 2>&1
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"
