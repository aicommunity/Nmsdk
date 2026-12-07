set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s10-artifact-publication-elder-publish-a1"
gate="$base/readbacks/s10-artifact-publication-elder-a1"
src="$base/source-artifact-publication-elder-evidence-a1"
branch=codex/timelearner-artifact-publication-elder-evidence-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$gate/process-exit-status.txt")" = 0
test ! -e "$src"
git -C "$base/source-order-fixed-a1" -c submodule.recurse=false worktree add -b "$branch" "$src" 1113fd0fe6c87d04dd2bd182d63067e7a16ffd08 > "$out/checkout.log" 2>&1
cd "$src"
GATE="$gate" python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,json,os
from pathlib import Path
from Scripts.StructTrain.TimeLearner.publisher import stage_artifact_set
g=Path(os.environ['GATE']);d=Path('Reports/StructTrain/TimeLearner/s10-artifact-publication-elder-a1');d.mkdir(parents=True,exist_ok=False)
text=(g/'tests.log').read_text();assert 'Ran 16 tests' in text and text.rstrip().endswith('OK')
(d/'tests.log').write_bytes((g/'tests.log').read_bytes())
(d/'manifest.json').write_text(json.dumps({'kind':'git_artifact_publication_validation','schema_version':1,
 'source_root':'1113fd0fe6c87d04dd2bd182d63067e7a0ef4f355dd52d8cf2d' if False else '1113fd0fe6c87d04dd2bd182d63067e7a16ffd08',
 'worker':'elder','tests':16,'seconds':4.56,'tests_use_real_temporary_git_repositories':True,
 'upstream_scientific_artifact_validation_proven':False,'all_producers_migrated':False,'full_stage_10_accepted':False,
 'scientific_verdict':None},indent=2)+'\n')
(d/'README.md').write_text('# Git artifact publication checks: elder\n\nSixteen real Git fixture tests passed on worker elder '
 'in 4.56 s, source 1113fd0fe. Includes schema-1 regression, schema-2 explicit transport and '
 'committed artifact byte checks, ignored selected image, sparse staging, symlink, duplicate/path traversal, '
 'wrong repository and original objects under local git replace. This receipt producer uses the new staging helper; '
 'its final root push is manual, so this is not evidence that every production producer uses schema 2. '
 'Scientific inventory validity, scheduler, lock recovery and complete stage 10 remain open.\n')
sums={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir() if p.is_file()}
m=d/'SHA256SUMS.json';m.write_text(json.dumps(sums,indent=2)+'\n')
print(stage_artifact_set(Path.cwd(),m.as_posix(),hashlib.sha256(m.read_bytes()).hexdigest()))
PY
git diff --cached --check
git commit -m 'Preserve elder validation of committed artifact closure and explicit publication transport' > "$out/commit.log"
python3 - <<'PY' > "$out/verification.json"
import hashlib,json
from pathlib import Path
from Scripts.StructTrain.TimeLearner.publisher import verify_artifact_set,_git
d=Path('Reports/StructTrain/TimeLearner/s10-artifact-publication-elder-a1');m=d/'SHA256SUMS.json'
print(json.dumps(verify_artifact_set(Path.cwd(),_git(Path.cwd(),'rev-parse','HEAD'),
 {'repository':'.','manifest':m.as_posix(),'manifest_sha256':hashlib.sha256(m.read_bytes()).hexdigest()})))
PY
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git "HEAD:refs/heads/$branch" > "$out/push.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git "refs/heads/$branch" | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD > "$out/commit.txt"

