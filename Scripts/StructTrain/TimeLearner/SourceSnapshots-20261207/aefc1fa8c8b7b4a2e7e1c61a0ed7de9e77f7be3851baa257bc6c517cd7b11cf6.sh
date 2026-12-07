set -euo pipefail
out=/home/user/timelearner-refactor/readbacks/s08-threshold-proposal-links-normal-a1
cd /home/user/timelearner-refactor/source-threshold-proposal-links-a1
trap 'echo $? > "$out/package-exit-status.txt"' EXIT
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY' > "$out/package.log" 2>&1
import hashlib,json,tarfile,io
from pathlib import Path
from Scripts.StructTrain.TimeLearner.tests.test_threshold_proposal_evidence import NativeThresholdProposalEvidenceTest,measurement
from Scripts.StructTrain.TimeLearner.calibration import select_threshold,confirm_threshold
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_evidence import load
base=Path('/home/user/timelearner-refactor')
native=base/'readbacks/s08-threshold-potential-normal-a3'
audit=base/'readbacks/s08-threshold-proposal-links-normal-a1'
NativeThresholdProposalEvidenceTest.root=native/'native'
import os
os.environ['TIMELEARNER_THRESHOLD_POTENTIAL_DIR']=str(native/'native')
NativeThresholdProposalEvidenceTest.setUpClass()
destination=Path('Reports/StructTrain/TimeLearner/s08-threshold-potential-normal-a3')
destination.mkdir(parents=True,exist_ok=False)
files={}
for p in (native/'native').rglob('*'):
 if p.is_file():files['native/'+p.relative_to(native/'native').as_posix()]=p.read_bytes()
for name in ('runtime-before.json','source-closure.txt','potential-2k.xml','potential-20k.xml','potential-2k-exit-status.txt','potential-20k-exit-status.txt'):
 files['producer/'+name]=(native/name).read_bytes()
for name in ('validation.json','tests.log','process-exit-status.txt','runner.sh'):
 files['independent-audit/'+name]=(audit/name).read_bytes()
runtime=load(native/'runtime-before.json')
files['producer/runtime-verification-at-packaging.json']=(json.dumps({'verified':True,'executable':str(verify_runtime(runtime)),'scientific_verdict':None},indent=2)+'\n').encode()
summaries=[]
def encode(value):return (json.dumps(value,allow_nan=False,indent=2)+'\n').encode()
def bundle(case,phase,m):
 evaluation=json.loads(json.dumps(m['evaluation_spec']))
 for t in evaluation['trials']:t['observation']='native/'+Path(t['observation']).name
 evaluation_name=case+'-'+phase+'-evaluation.json'
 files[evaluation_name]=encode(evaluation)
 descriptor={'kind':'timelearner_threshold_measurement_set','schema_version':1,'measurements':[{
  'candidate':'native/'+case+'_proposal_candidate.json','evaluation':evaluation_name,'execution':m['execution']}]}
 files[case+'-'+phase+'-measurements.json']=encode(descriptor)
for case,source,characterization,proposal,search,spec in NativeThresholdProposalEvidenceTest.cases:
 if search is None:
  summaries.append({'case':case,'proposal_status':proposal['status'],'selection':None,'confirmation':None});continue
 selection=select_threshold(spec,[search],source)
 files[case+'-spec.json']=encode(spec)
 files[case+'-selection.json']=encode(selection)
 bundle(case,'search',search)
 confirmation=None
 if selection['status']=='pending_confirmation':
  fresh=measurement(native/'native',case,'proposal_confirmation',search['candidate'],selection['sha256'])
  confirmation=confirm_threshold(spec,[search],source,selection,fresh)
  bundle(case,'confirmation',fresh)
  files[case+'-confirmation.json']=encode(confirmation)
 summaries.append({'case':case,'proposal_status':proposal['status'],'threshold':proposal['threshold'],
  'selection_status':selection['status'],'confirmation_status':None if confirmation is None else confirmation['status'],
  'calibrated_from_primary_data':False if confirmation is None else confirmation['calibrated'],
  'native_execution_verified_by_python':False,'fixture_final_state':'original_recognition_restored','scientific_verdict':None})
files['calibration-summary.json']=encode(summaries)
archive=destination/'primary.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(files.items()):
  item=tarfile.TarInfo(name);item.size=len(data);item.mtime=0;item.mode=0o644
  tar.addfile(item,io.BytesIO(data))
metadata={'kind':'timelearner_threshold_potential_primary_bundle','schema_version':1,
 'native_root':'2f773b934e6285655875b024fdc6e2f6aff3efd9','native_pulse':'7f177359e7664da3243ece9404e07508cb2dfdc2',
 'independent_reader_root':'6b03832182e281d6d1c7534a84ba7b300035ec75',
 'scope':'four completed NativeThresholdPotential cases; legacy phases and ASan acceptance remain separate',
 'native_cases':4,'independent_tests':8,'full_16_case_gate_accepted':False,
 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'files':[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())],
 'summaries':summaries,'scientific_verdict':None}
(destination/'manifest.json').write_bytes(encode(metadata))
(destination/'README.md').write_text('# Native measured-threshold controls, Elder normal a3\n\nFour completed Classic/Branch N1 cases at 2000/20000 Hz and eight independent checks passed.\nThis scoped bundle does not accept the remaining legacy phases, the ASan matrix, stage 8, or scientific selectivity.\nAll native models, primary training CSV and complete threshold-potential trials are losslessly retained in primary.tar.xz.\nThe fixture restores the original recognition state after probes; data confirmation is not native calibrated-state commit.\n\nExtract into a new directory, verify member hashes from manifest.json, and use reader revision in that manifest.\nEach CASE-spec.json and CASE-search-measurements.json can be passed to calibrate select with native/CASE_learned_state.json.\nFor a pending selection use CASE-confirmation-measurements.json with calibrate confirm and the recomputed selection.\nChoose new output filenames. The archive includes derived reference results for exact comparison.\nThe raw native/CASE_*_calibration_design.json declares all four presentations and separates reset primary from continuous robustness.\nReadable diagrams for one ASan pilot are published separately; complete multi-case caches remain pending.\n')
sums={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.iterdir() if p.is_file()}
(destination/'SHA256SUMS.json').write_bytes(encode(sums))
print(json.dumps({'files':len(files),'archive_bytes':archive.stat().st_size,'summaries':summaries}),flush=True)
PY
git add Reports/StructTrain/TimeLearner/s08-threshold-potential-normal-a3
git commit -m 'Preserve measured threshold proposals and primary proof for four normal controls'
git -c push.recurseSubmodules=no push origin HEAD
git rev-parse HEAD
