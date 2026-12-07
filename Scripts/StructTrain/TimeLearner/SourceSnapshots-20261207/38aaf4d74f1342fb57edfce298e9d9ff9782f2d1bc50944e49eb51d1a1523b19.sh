set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-console-publish-normal-a2"
repo="$base/source-order-fixed-a1"
src="$base/source-native-posttune-console-evidence-normal-a2"
branch=codex/timelearner-native-posttune-console-evidence-normal-a2
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
for n in s08-native-posttune-console-build-normal-a1 s08-native-posttune-console-normal-a2 s08-native-posttune-console-latest-reader-normal-a2 s08-native-posttune-console-calibration-provenance-normal-a3; do
 test "$(cat "$base/readbacks/$n/process-exit-status.txt")" = 0
done
test ! -e "$src"
git -C "$repo" -c fetch.recurseSubmodules=false fetch origin 1f531f7a766227c69f31118b9067662da68783f9 > "$out/checkout.log" 2>&1
git -C "$repo" -c submodule.recurse=false worktree add -b "$branch" "$src" 1f531f7a766227c69f31118b9067662da68783f9 >> "$out/checkout.log" 2>&1
cd "$src"
BASE="$base" python3 -u - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,os,tarfile
from collections import Counter
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest
b=Path(os.environ['BASE'])/'readbacks';gate=b/'s08-native-posttune-console-normal-a2'
load=lambda p:json.loads(p.read_bytes())
controls=load(gate/'runs/controls.json')['records'];assert len(controls)==18
for r in controls:
 audit_run_manifest(gate/'runs'/r['name']/'run-manifest.json',post_tune=True)
assert Counter(r['expected_status'] for r in controls)==Counter(calibrated=9,search_unresolved=7,budget_exhausted=2)
for top in ('Classic','Branch'):
 audit_run_manifest(gate/'calibration-cli-regressions'/top/'run-manifest.json')
def passed(path,count):
 s=path.read_text();assert 'Ran '+str(count)+' tests' in s and s.rstrip().endswith('OK'),path
passed(gate/'posttune-reader.log',4)
s=(gate/'calibration-reader.log').read_text();assert 'Ran 8 tests' in s and s.rstrip().endswith('OK (skipped=1)')
passed(b/'s08-native-posttune-console-latest-reader-normal-a2/reader.log',4)
passed(b/'s08-native-posttune-console-calibration-provenance-normal-a3/reader.log',4)
dest=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-console-normal-a2');dest.mkdir(parents=True,exist_ok=False)
files={}
for name,prefix in [
 ('s08-native-posttune-console-build-normal-a1','build'),
 ('s08-native-posttune-console-normal-a1','loader-environment-rejected-a1'),
 ('s08-native-posttune-console-normal-a2','native-production'),
 ('s08-native-posttune-console-latest-reader-normal-a2','latest-reader'),
 ('s08-native-posttune-console-calibration-provenance-normal-a3','calibration-provenance-recovery')]:
 root=b/name
 for directory,dirs,names in os.walk(root):
  dirs[:]=[d for d in dirs if d!='analysis-source']
  for n in dirs:assert not (Path(directory)/n).is_symlink()
  for n in names:
   p=Path(directory)/n;assert p.is_file() and not p.is_symlink()
   files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mtime=0;info.mode=0o644;tar.addfile(info,io.BytesIO(raw))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
manifest={'kind':'native_posttune_console_normal_bundle','schema_version':1,
 'binary_source_root':'ffd5b15a264f6d66e131230ddd301ef8ae754ea3',
 'binary_pulse_head':'baba3c39dc50b8703afb4ba89b7a2370c4f9ae73','core_source':'c8a1995019be944acb0cbfd7f40d6ff7cba111c9',
 'initial_reader_source_root':'74f49a5f08f46a16a3bd5e98b589d6dc63025417','latest_reader_source_root':'b884691c402a469aea948eb0237ec24715560184',
 'posttune_operations':18,'posttune_outcomes':dict(Counter(r['expected_status'] for r in controls)),
 'calibration_regression_operations':6,'additional_calibration_cli_operations':2,'model_tick_stop_controls':2,
 'strict_native_cli_rejections':4,'new_reader_checks':4,'latest_reader_repeat_checks':4,
 'calibration_worker_checks':8,'calibration_provenance_recovery_checks':4,
 'initial_calibration_module_missing_provenance_fixture':True,
 'loader_environment_rejection_native_started':False,'analysis_source_excluded_because_available_in_git':True,
 'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())],
 'full_visual_acceptance':False,'full_stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_text('# Native measured PostTune through production Console\n\n'
 'Elder ran 18 owned PostTune jobs through the real Python CLI and freshly built Console: '
 'Classic/Branch N1, two inputs, 2000 Hz, all five modes, Auto/LTZone/SomaSum, silent threshold and recording budget. '
 'Nine are calibrated, seven search_unresolved, two budget_exhausted. All source Train outcomes remain unresolved; '
 'calibrated same-pair confirmations do not establish independent or eight-pattern classification.\n\n'
 'The same Console passed six direct calibration regressions, two extra public calibration CLI jobs, '
 'two model-tick diagnostic stops and four strict no-output native parser/mode rejections. '
 'Four new PostTune reader checks passed (135.837 s), the latest test revision repeated four checks (136.718 s), '
 'and eight calibration-worker checks passed (148.170 s). An absent fixture skipped a separate provenance class; '
 'four actual provenance checks subsequently passed (19.011 s), without repeating those native jobs.\n\n'
 'A1 failed the loader-environment guard before any native process started. A2 used the original runtime manifest '
 'and matching environment without rebuilding. Primary archive includes this rejected attempt and all final artifacts; '
 'analysis source is referenced by exact Git commits rather than duplicated.\n\n'
 'Production PostTune ASan, full profile/frequency/dimension matrix, all new production waveform reports, '
 'learner property dispatch and continuation remain open. This is scoped evidence, not stage 8 acceptance.\n')
sums={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}
(dest/'SHA256SUMS.json').write_bytes(encode(sums))
print(json.dumps({'members':len(files),'archive_bytes':(dest/'primary.tar.xz').stat().st_size,'outcomes':manifest['posttune_outcomes']}))
PY
artifact=Reports/StructTrain/TimeLearner/s08-native-posttune-console-normal-a2
git add --sparse "$artifact"
git diff --cached --check
git commit -m 'Preserve production PostTune eighteen jobs and shared calibration regression provenance' > "$out/commit.log"
python3 - <<'PY' > "$out/commit-verification.json"
import hashlib,json,subprocess
from pathlib import Path
d=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-console-normal-a2')
s=json.loads(subprocess.check_output(['git','show','HEAD:'+(d/'SHA256SUMS.json').as_posix()]))
for name,h in s.items():
 assert hashlib.sha256(subprocess.check_output(['git','show','HEAD:'+(d/name).as_posix()])).hexdigest()==h,name
print(json.dumps({'committed_artifacts_verified':len(s)+1}))
PY
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
head=$(git rev-parse HEAD)
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$head"
git rev-parse HEAD > "$out/commit.txt"

