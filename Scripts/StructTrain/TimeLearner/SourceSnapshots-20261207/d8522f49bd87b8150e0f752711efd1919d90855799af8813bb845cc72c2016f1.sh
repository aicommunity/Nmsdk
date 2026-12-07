set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-calibration-grid-evidence-normal-a1"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1220075 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-calibration-grid-audit-normal-a2/process-exit-status.txt")" = 0
cd "$base/source-calibration-grid-evidence-normal-a1"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
from Scripts.StructTrain.TimeLearner.calibration_transaction_evidence import audit_native_calibration_transaction
base=Path('/home/user/timelearner-refactor/readbacks')
native=base/'s08-calibration-grid-normal-a2';previous=base/'s08-calibration-grid-normal-a1'
reader=base/'s08-calibration-grid-audit-normal-a2';old_reader=base/'s08-calibration-grid-audit-normal-a1'
for root in (native,previous,reader,old_reader):assert (root/'process-exit-status.txt').read_text().strip()=='0',str(root)
gate=load(native/'validation.json');assert gate['native_cases']==2 and gate['context_guards']==4
for root in (reader,old_reader):
 r=load(root/'validation.json');assert (r['tests'],r['errors'],r['failures'],r['skips'])==(17,0,0,0)
sources={load(p)['sha256']:load_case(p) for p in (native/'native').glob('*_learned_state.json')}
audits=[]
paths=sorted((native/'native').glob('*_grid_transaction.json'))+sorted((native/'native').glob('*_grid_context_guard.json'))
assert len(paths)==16
for path in paths:
 p=load(path);audit=audit_native_calibration_transaction(p,sources[p['source_recognition']['source_solo']['sha256']])
 assert audit['transaction_evidence_consistent'] is True
 audits.append({'path':path.name,'audit':audit})
dest=Path('Reports/StructTrain/TimeLearner/s08-calibration-grid-normal-a2');dest.mkdir(parents=True,exist_ok=False)
files={}
for root,prefix in ((native,'native-v2'),(previous,'native-v1'),(reader,'independent-v2'),(old_reader,'independent-v1'),(base/'s08-grid-prepare-normal-a1','inactive-cache-dedup')):
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.xml','.log','.txt','.gz','.ini'):
   files[prefix+'/'+p.relative_to(root).as_posix()]=p.read_bytes()
encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
files['independent-transaction-audits.json']=encode(audits)
archive=dest/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
manifest={'kind':'timelearner_native_calibration_grid_normal_bundle','schema_version':1,
 'native_root':'c83f0ca4c7f11cb1957d690f7297fdbaaf110c8a','native_pulse':'c36e27273b194752b3ad78184b8205c351bf3ce2',
 'native_cases':2,'transaction_reports':12,'context_guard_reports':4,
 'reader_root':'b1b8f0611c818afc0128ff7b04193b5ecac25191','reader':load(reader/'validation.json'),
 'previous_native_root':'6f116ef54281a36fe5161ff3041f4eee27e3af7b','previous_native_pulse':'dcc266aa1213fc88d9ee6d49b7230128f1c35326',
 'previous_reader_root':'aaf59e69006a0583dd4ffbedb208c70e7c76c906','previous_reader':load(old_reader/'validation.json'),
 'counting_note':'Seventeen tests are eight transaction audits and nine existing calibrated-state regressions; old/new gates overlap and are not independent scientific repetitions.',
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':n,'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()} for n,d in sorted(files.items())],
 'asan_accepted':False,'transaction_visual_reports_accepted':False,'production_cli_worker_accepted':False,'stage_8_accepted':False,'scientific_verdict':None}
(dest/'manifest.json').write_bytes(encode(manifest))
(dest/'README.md').write_bytes(('# Native threshold-grid transaction: normal evidence\n\n'
 'Elder passed two real Classic/Branch N1 2000 Hz cases on c83f0ca4c7f11cb1957d690f7297fdbaaf110c8a / PulseLib c36e27273b194752b3ad78184b8205c351bf3ce2. The native driver explores every candidate in its declared budget prefix, independently rebuilds the selected candidate, runs fresh confirmation and imports/verifies the committed calibrated model. It makes no nested Calculate calls or model-clock advances.\n\n'
 'Twelve transaction records cover successful commit, nonseparable full grid, budget exhaustion, queued/running cancellation and foreign owner Reset. Four additional context controls reject changed frequency or a backwards clock without foreign rollback. Seventeen independent tests (eight transaction evidence tests plus nine calibrated-state/frozen regressions) passed. All primary raw observations, source CSV/models, before/after runtime evidence, both native snapshots and reader logs are archived. An additional independent audit rechecks all sixteen current records. The source training outcome remains search_unresolved. These two-pattern controls do not demonstrate converged training, independent Test or August replay.\n\n'
 'Source model schema 1 binds the selected threshold and fresh confirmation; full grid records are in this transaction report, not embedded in the standalone model proof. This limitation is explicit in both producer and reader. Diagnostic-only partial records cannot establish calibration or physical rollback merely by being self-consistent.\n\n'
 'The archive also preserves the verified hardlink deduplication receipt for inactive static-library caches; no primary experimental data were deleted. No binary/image caches are stored. All-pattern readable transaction plots remain a required subsequent report step. ASan, production CLI/worker integration, full PostTune, complete mode/profile matrix and stage 8 remain open. Scientific verdict is null.\n').encode())
(dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
print(json.dumps({'members':len(files),'archive_bytes':archive.stat().st_size,'audited_transactions':len(audits)}))
PY
git add Reports/StructTrain/TimeLearner/s08-calibration-grid-normal-a2
git commit -m 'Preserve native threshold grid commit rollback and context-guard evidence'
git -c push.recurseSubmodules=no push origin HEAD
test "$(git ls-remote origin refs/heads/codex/timelearner-grid-evidence-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
