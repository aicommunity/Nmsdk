set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-codec-publish-normal-a1"
gate="$base/readbacks/s08-native-posttune-codec-normal-a1"
repo="$base/source-native-posttune-controller-n0-evidence-normal-a1"
src="$base/source-native-posttune-codec-evidence-normal-a1"
branch=codex/timelearner-native-posttune-codec-evidence-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$gate/process-exit-status.txt")" = 0
test ! -e "$src"
git -C "$repo" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git d48837f1ad9e49029493932ddabffe214c2827c5 > "$out/checkout.log" 2>&1
git -C "$repo" -c submodule.recurse=false worktree add --no-checkout -b "$branch" "$src" d48837f1ad9e49029493932ddabffe214c2827c5 >> "$out/checkout.log" 2>&1
git -C "$src" sparse-checkout init --cone
git -C "$src" sparse-checkout set Scripts
git -C "$src" -c submodule.recurse=false checkout "$branch" >> "$out/checkout.log" 2>&1
cd "$src"
GATE="$gate" PYTHONDONTWRITEBYTECODE=1 python3 -u - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,os,tarfile,xml.etree.ElementTree as ET
from pathlib import Path
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
g=Path(os.environ['GATE']);validation=json.loads((g/'validation.json').read_bytes())
assert validation['codec_cases']==3 and validation['original_production_jobs_decoded']==18
assert validation['actual_owned_console_ab_jobs']==2 and all(r['exact_transaction_and_model_bytes'] for r in validation['rows'])
xml=ET.parse(g/'native.xml').getroot();assert int(xml.attrib['tests'])==3 and not xml.findall('.//skipped')
d=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-codec-normal-a1');d.mkdir(parents=True,exist_ok=False)
files={}
for directory,dirs,names in os.walk(g):
 dirs[:]=[name for name in dirs if name!='baseline-source']
 for name in names:
  p=Path(directory)/name;assert not p.is_symlink()
  files[p.relative_to(g).as_posix()]=p.read_bytes()
with tarfile.open(d/'primary.tar.xz','w:xz',preset=6) as tar:
 for name,raw in sorted(files.items()):
  row=tarfile.TarInfo(name);row.size=len(raw);row.mode=0o644;row.mtime=0;tar.addfile(row,io.BytesIO(raw))
encode=lambda x:(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
(d/'manifest.json').write_bytes(encode({'kind':'native_posttune_configuration_mechanical_proof','schema_version':1,
 'source_root':'d48837f1ad9e49029493932ddabffe214c2827c5','source_pulse':'30f737c8e445bc76be21c1e37eec1d1b99b90a6e',
 'original_source_commit':'3c1751f977b26a6d6a1d82065f34a44c456a1b41',
 'codec_cases':3,'codec_seconds':float(xml.attrib['time']),'original_production_jobs_decoded':18,
 'actual_owned_console_jobs':2,'exact_transaction_and_model_bytes':True,
 'archive_sha256':hashlib.sha256((d/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in sorted(files.items())],
 'learner_dispatch_implemented':False,'full_stage_8_accepted':False,'scientific_verdict':None}))
(d/'README.md').write_bytes(('# Shared PostTune configuration: mechanical production proof\n\n'
 'Root d48837f1 / PulseLib 30f737c8: the production Console now uses the common strict typed decoder '
 'instead of its own nine-control parser. No physical model, mathematical target, native scheduling or algorithm was changed. '
 'Three native codec cases passed without skips, including all 18 original published production jobs and direct numeric field bindings, '
 'malformed fields/types/budgets/nonfinite controls.\n\n'
 'Two actual owned Console A/B jobs, Classic-auto_metric and Branch-synthetic, used the original unchanged '
 'job documents and primary sources. Both transaction.json and final model.json matched the original Git primary bytes exactly; '
 'portable production run audits passed. The original source was reconstructed from commit '
 '3c1751f977b26a6d6a1d82065f34a44c456a1b41. The baseline-source extraction is reproducible from that bundle '
 'and is not duplicated in this archive; extraction recipe and expected digests are preserved.\n\n'
 'This scoped mechanical acceptance does not implement learner-property phase dispatch, continuation, '
 'the full mode/profile/frequency matrix or independent scientific classification. The configured optional-mode guard remains.\n').encode())
m=d/'SHA256SUMS.json';m.write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir() if p.is_file()}))
print(stage_artifact_set(Path.cwd(),m.as_posix(),hashlib.sha256(m.read_bytes()).hexdigest()))
print(json.dumps({'members':len(files),'archive_bytes':(d/'primary.tar.xz').stat().st_size}))
PY
git diff --cached --check
git commit -m 'Preserve shared PostTune decoder and byte-exact production A B proof' > "$out/commit.log"
python3 - <<'PY' > "$out/verification.json"
import hashlib,json
from pathlib import Path
from Scripts.StructTrain.TimeLearner.publisher import verify_artifact_set,_git
m=Path('Reports/StructTrain/TimeLearner/s08-native-posttune-codec-normal-a1/SHA256SUMS.json')
print(json.dumps(verify_artifact_set(Path.cwd(),_git(Path.cwd(),'rev-parse','HEAD'),
 {'repository':'.','manifest':m.as_posix(),'manifest_sha256':hashlib.sha256(m.read_bytes()).hexdigest()})))
PY
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"

