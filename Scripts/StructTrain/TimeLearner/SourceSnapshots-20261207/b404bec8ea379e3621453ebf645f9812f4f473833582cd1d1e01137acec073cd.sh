set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s09-native-pipeline-evidence-normal-a1
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
cd /home/user/timelearner-refactor/source-native-pipeline-evidence-normal-a1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,io,json,tarfile
from pathlib import Path
base=Path('/home/user/timelearner-refactor/readbacks')
for name,description in (
 ('s08-worker-support-normal-a1','Mechanical worker support extraction: six actual Console calibration jobs; complete transaction JSON equals the pre-extraction baseline. This does not cover subsequent fresh-model bootstrap and new worker operations.'),
 ('s09-native-pipeline-normal-a1','Four cold initial configurations: Classic/Branch x N0/N1; twelve actual Console phases Train -> identity recognition export -> fixed-threshold frozen evaluation. Each Train ends search_unresolved, not Exact. All complete observations are valid and full model stays unchanged through evaluation. This is a two-pattern transport/measurement control, not August replay, all-eight scientific acceptance, independent calibration, full optional-mode coverage or stage completion.')):
 source=base/name;assert (source/'process-exit-status.txt').read_text().strip()=='0'
 validation=json.loads((source/'validation.json').read_bytes())
 assert json.loads((source/'runtime-after.json').read_bytes())['verified'] is True
 dest=Path('Reports/StructTrain/TimeLearner')/name;dest.mkdir(parents=True,exist_ok=False)
 files={}
 for p in sorted(source.rglob('*')):
  assert not p.is_symlink()
  if p.is_file() and p.suffix in ('.json','.csv','.log','.txt','.xml','.ini','.sh'):
   files[p.relative_to(source).as_posix()]=p.read_bytes()
 with tarfile.open(dest/'primary.tar.xz','w:xz',preset=6) as tar:
  for n,data in sorted(files.items()):
   info=tarfile.TarInfo(n);info.size=len(data);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(data))
 encode=lambda v:(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
 runtime=json.loads((source/'runtime-before.json').read_bytes())
 manifest={'kind':'timelearner_native_worker_gate_bundle','schema_version':1,'validation':validation,
  'source_closure':runtime['source_closure'],'runtime_fingerprint':runtime['runtime_fingerprint'],
  'archive_sha256':hashlib.sha256((dest/'primary.tar.xz').read_bytes()).hexdigest(),
  'files':[{'path':n,'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()} for n,d in sorted(files.items())],
  'scientific_verdict':None,'all_visual_reports_accepted':False,'whole_stage_accepted':False}
 (dest/'manifest.json').write_bytes(encode(manifest))
 (dest/'README.md').write_bytes(('# '+name+'\n\n'+description+'\n\nAll primary trial CSV/JSON, complete model packages, jobs, execution records, initial readbacks, source closure, runtime before/after and build logs are compressed losslessly. No executables or full figure cache are stored. Reproduce temporal soma/input plots from these primaries on M40. Visual report acceptance remains open for this gate.\n').encode())
 (dest/'SHA256SUMS.json').write_bytes(encode({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}))
 print(name,len(files),(dest/'primary.tar.xz').stat().st_size,flush=True)
PY
git add --sparse Reports/StructTrain/TimeLearner/s09-native-pipeline-normal-a1 Reports/StructTrain/TimeLearner/s08-worker-support-normal-a1
git commit -m 'Preserve four cold native Train export frozen evaluation controls and separate mechanical support gate'
git -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD > "$out/publish.log" 2>&1
test "$(git ls-remote git@github.com:aicommunity/Nmsdk.git refs/heads/codex/timelearner-native-pipeline-evidence-normal-a1 | cut -f1)" = "$(git rev-parse HEAD)"
git rev-parse HEAD
