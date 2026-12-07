set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s08-posttune-observation-regression-publish-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd /home/user/timelearner-refactor/source-posttune-fixed-evidence-normal-a1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks');files={};validation={}
sources=[('s08-posttune-observation-regression-normal-a1','native-regressions'),('s08-posttune-observation-reader-normal-a2','peak-replay-reader'),
 ('s12-posttune-status-cldesc-a1','metadata-transport-failed-a1'),('s12-posttune-status-cldesc-a2','metadata-source-a2')]
for name,prefix in sources:
 p=base/name
 if prefix!='metadata-transport-failed-a1':assert (p/'process-exit-status.txt').read_text().strip()=='0'
 if (p/'validation.json').exists():validation[prefix]=json.loads((p/'validation.json').read_bytes())
 for f in sorted(p.rglob('*')):
  assert not f.is_symlink()
  if f.is_file() and f.suffix in ('.json','.csv','.xml','.log','.txt','.sh'):
   files[prefix+'/'+f.relative_to(p).as_posix()]=f.read_bytes()
v=validation['native-regressions'];assert (v['tests'],v['errors'],v['failures'],v['skips'])==(37,0,0,0)
v=validation['peak-replay-reader'];assert (v['tests'],v['errors'],v['failures'],v['skips'])==(6,0,0,0) and v['sample_peak_replay'] is True
v=validation['metadata-source-a2'];assert v['xml_files']==2 and len(v['properties'])==4 and v['native_runtime_test'] is False
assert json.loads((base/sources[0][0]/'runtime-after.json').read_bytes())['verified'] is True
dest=Path('Reports/StructTrain/TimeLearner/s08-posttune-observation-regression-normal-a1');dest.mkdir(parents=True,exist_ok=False)
with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
 for n,raw in sorted(files.items()):
  info=tarfile.TarInfo(n);info.size=len(raw);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
(dest/'manifest.json').write_bytes(encode({'kind':'legacy_posttune_observation_regression_bundle','schema_version':1,
 'validation':validation,'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())],
 'all_visual_reports_accepted':False,'full_stage_8_accepted':False,'scientific_verdict':None}))
(dest/'README.md').write_bytes(('# TL-037 normal regression and stronger primary analysis\n\n'
 'The immutable A2 binary root e3fe53408b861b49c0e0ddc6c3de9acc548a9e54 / PulseLib 39810a760103d2e5d5a5b9e6ae6575290522b20c passes 37 additional native cases (318.086 seconds): transient stimulus, graph boundaries, owner policy, lifecycle/listener guards and native reconstruction. These are separate from the twelve addressed A2 cases, not a rerun of one 49-case invocation. Negative-control error log lines are retained; JUnit has no failures/errors/skips.\n\n'
 'Reader a153c052af7cfd2953e2fe2a1ce087bc7b5f2cc7 passes six checks (5.867 seconds), including direct replay of both actual sample peaks from all raw CSV rows and rejection of a forged finite peak. This strengthens analysis of the same four physical traces without new simulation or figure regeneration. The earlier five-check receipt and running renderer source remain separate snapshots.\n\n'
 'Bin 97dd1943 metadata validation covers two XML documents and four source-declared ptPubState properties (258); it is not a native UI/runtime test. Failed transport assertion A1 and corrected ASCII-escaped JSON A2 are both preserved; valid UTF-8 repository content did not change during that correction.\n\n'
 'All native primary traces, metadata, models, runtime/source closure and logs are lossless. Full visual reports for these regression waveforms and ASan scope remain separately tracked, as does the full original refactoring plan. No scientific verdict is claimed.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
git add --sparse Reports/StructTrain/TimeLearner/s08-posttune-observation-regression-normal-a1
git commit -m 'Preserve TL-037 thirty seven regressions six peak replay checks and source status metadata receipts'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-posttune-regression-evidence-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
