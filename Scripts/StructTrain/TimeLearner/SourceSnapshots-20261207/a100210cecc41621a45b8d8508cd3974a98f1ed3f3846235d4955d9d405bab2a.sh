set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-controller-publish-normal-a2";src="$base/source-posttune-fixed-evidence-normal-a1"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$base/readbacks/s08-native-posttune-controller-normal-a2/process-exit-status.txt")" = 0
test "$(cat "$base/readbacks/s08-recognition-scope-ab-normal-a2/process-exit-status.txt")" = 0
test -z "$(git -C "$src" status --porcelain --untracked-files=no --ignore-submodules=all)"
git -C "$src" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 44a1598af2cfdd2fa1703d5ea70f8f1e8beabc9b > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false switch -c codex/timelearner-native-posttune-controller-evidence-normal-a2 FETCH_HEAD >> "$out/checkout.log" 2>&1
cd "$src"
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks');files={};validations={}
sources=[('s08-native-posttune-controller-normal-a2','controller-fixed-a2'),
 ('s08-native-posttune-controller-normal-a1','controller-budget-failure-a1'),
 ('s08-recognition-scope-ab-normal-a1','scope-missing-fixture-a1'),('s08-recognition-scope-ab-normal-a2','scope-recovery-a2'),
 ('s08-native-posttune-worker-publish-normal-a1','publication-short-ref-failure-a1'),
 ('s08-native-posttune-worker-publish-normal-a2','publication-full-ref-recovery-a2')]
for name,prefix in sources:
 p=base/name
 expected={'controller-budget-failure-a1':'1','scope-missing-fixture-a1':'1','publication-short-ref-failure-a1':'128'}.get(prefix,'0')
 assert (p/'process-exit-status.txt').read_text().strip()==expected,(name,expected)
 if (p/'validation.json').exists():validations[prefix]=json.loads((p/'validation.json').read_bytes())
 for f in sorted(p.rglob('*')):
  assert not f.is_symlink()
  if f.is_file() and f.suffix in ('.json','.csv','.xml','.log','.txt','.sh','.pid'):
   files[prefix+'/'+f.relative_to(p).as_posix()]=f.read_bytes()
v=validations['controller-fixed-a2'];assert (v['tests'],v['errors'],v['failures'],v['skips'])==(10,0,0,0)
assert json.loads((base/'s08-native-posttune-controller-normal-a2/runtime-after.json').read_bytes())['verified'] is True
reader=(base/'s08-native-posttune-controller-normal-a2/reader.log').read_text()
assert 'Ran 19 tests' in reader and reader.endswith('OK\n')
v=validations['scope-recovery-a2'];assert v['ownership_json_pairs_exact']==8 and v['grid_csv_pairs_exact']==28 and v['separate_actual_grid_cases_per_binary']==2
summaries=[]
for path in sorted((base/'s08-native-posttune-controller-normal-a2/native').glob('*_post_tune_*.json')):
 r=json.loads(path.read_bytes())
 if r.get('kind')=='native_post_tune_transaction':
  final=r['calibrated_package'];summaries.append({'file':path.name,'mode':r['mode'],'metric':r['metric'],'status':r['status'],'reason':r['reason'],
   'measured_weight_candidates':len(r['candidates']),'selected_index':r['selected_index'],
   'confirmation_counts':final.get('calibration_proof',{}).get('confirmation_assessment',{}).get('pooled_counts')})
assert len(summaries)==24
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
files['controller-outcomes.json']=encode(summaries)
dest=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-controller-normal-a2');dest.mkdir(parents=True,exist_ok=False)
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for n,raw in sorted(files.items()):
  info=tarfile.TarInfo(n);info.size=len(raw);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
(dest/'manifest.json').write_bytes(encode({'kind':'native_posttune_controller_normal_bundle','schema_version':1,
 'validation':validations,'controller_outcomes':summaries,'independent_checks':19,
 'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())],
 'full_visual_acceptance':False,'full_stage_8_accepted':False,'scientific_verdict':None}))
(dest/'README.md').write_text('# Native PostTune measured search and guarded calibration: normal A2\n\nRoot 44a1598af2cfdd2fa1703d5ea70f8f1e8beabc9b / PulseLib c8a1995019be944acb0cbfd7f40d6ff7cba111c9: 10/10 actual native cases (501.475 seconds), 19/19 independent checks (192.578 seconds), no skips. Two main Classic/Branch N1/2000Hz fixtures exercise 24 full parent transactions: all five weight modes, Auto/LTZone/SomaSum, actual threshold-grid/fresh-confirmation commit, negative silent grid, real recording budget, cancellation before/after delegation, foreign trial preservation. Eight existing ownership regressions also pass. Exact raw observations, model archives, complete searches, selected-state proofs, JUnit and runtime/source/build receipts are lossless.\n\nBoth topologies confirm the two-pattern pair in Off/KeepDone/Auto/Soma controls; Classic also confirms CanonRmin. Branch CanonRmin, both FlatLastR and both one-pass SearchSynthetic remain search_unresolved on the declared grid and restore the entire source. Synthetic measures three unique physical candidates and rejects four duplicates. These are calibrated or negative implementation controls with source Train search_unresolved, not independent training repetitions or an eight-pattern scientific result.\n\nA1 preserves the newly detected false recording-budget exhaustion: permissive maximum_samples caps were counted as physical trial lengths. A2 bounds by duration/frequency plus closure guard; thresholds, model and physical tolerances stay unchanged. Scope A/B is separately preserved: A1 really passes two grid cases per binary but skips eight missing-fixture cases, so its supervisor fails. Recovery A2 executes all eight ownership cases on each binary (45.648/45.595 seconds), four independent checks on each, and proves 28 physical CSV pairs plus eight JSON controls exactly equal. No skipped run is called 10/10. Failed abbreviated-ref publication and full-SHA recovery are included as metadata-only attempts.\n\nASan, new-controller full soma/input visuals, public learner/Console dispatch, continuation, the full mode/profile/frequency matrix and the complete original plan remain open. The older candidate/frozen waveform reports are different snapshots, not visual acceptance of these new transactions.\n')
(dest/'SHA256SUMS.json').write_bytes(encode({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in dest.iterdir() if f.is_file()}))
print(len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
git add --sparse Reports/StructTrain/TimeLearner/s08-native-posttune-controller-normal-a2
git commit -m 'Preserve measured native PostTune search calibration and rollback gates with exact scope AB evidence'
python3 - <<'PY' > "$out/commit-closure.json"
import hashlib,json,subprocess
from pathlib import Path
p=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-controller-normal-a2')
for n,h in json.loads((p/'SHA256SUMS.json').read_bytes()).items():
 assert hashlib.sha256(subprocess.check_output(['git','show','HEAD:'+(p/n).as_posix()])).hexdigest()==h
print(json.dumps({'commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'artifact_closure_verified':True}))
PY
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-native-posttune-controller-evidence-normal-a2 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
