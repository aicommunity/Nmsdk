from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
def read(name):
 v=json.loads((T/('tl-cycle-'+name+'-20261130.json')).read_bytes());assert v['rc']==0;return json.loads(v['stdout'])
gate=read('Jump12-cohort-recovery-gate-r4-20261201');state=read('Jump12-actual-parallel-cohort-r2-20261201');native=[p for p in state['groups']if '/run/process/contained'in p['path']and p['proc']['identity_live']]
assert len(native)==2 and state['files']['progress.json']['value']['completed_cases']==2
j='branch-rs-balanced-short16-parallel4-jump12-20261201-r2';q=json.loads((T/(j+'-controls')/'request.json').read_bytes())
dest=R/'Docs/StructTrain/TimeLearner/ParallelGrowthRecovery-20261201.json';print(json.dumps(write_json_record(dest,dict(kind='timelearner_parallel_closed_unit_recovery',schema_version=1,
 source_root_commit='8cbc4a410',recovery_gate_parts=gate,continuation_request=q,continuation_dispatch=read(j+'-dispatch'),actual_continuation=state,
 original_case_failures_retained=True,metadata_gate_unit_completed=False,individual9_tests_and_actual2_case_audits_verified=True,
 original_two_Native_cases_not_repeated=True,remaining_new_Native_conditions=14,all16_completed=False,scientific_verdict=None),output_root=dest.parent)['file']))
