from pathlib import Path
import os,sys,json,datetime,hashlib
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
v=json.loads((T/'tl-parallel-peak-followup-20261201.json').read_bytes());linux={}
for name in ['Elder','M40','Jump12','Worker4']:
 x=v[name];linux[name]=dict(UTC=x['UTC'],memory=x['memory'],disks=x['disks'],load=x['load'],live_services=[r for r in x['services']if r['MainPID']!='0'])
def read(name):return json.loads(json.loads((T/name).read_bytes())['stdout'])
win=read('tl-cycle-Win8-audit-cohort-and-Native-peaks-20261201-20261130.json')
source=read('tl-cycle-Win14-benchmark-source-contract-20261201-20261130.json')
def dispatch(job):
 p=T/('tl-cycle-'+job+'-hidden-dispatch-20261130.json');return json.loads(json.loads(p.read_bytes())['stdout'])
out=dict(kind='timelearner_parallel_capacity_growth_observation',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),Linux=linux,
 closed_Branch_Ns_training_peaks=win['completed_Native_job_limits'],
 fixed_Classic_Ns_evaluation_baseline=dict(source_job=source['job']['job_source'],old_limits=source['limits'],old_wall_seconds=source['retained_result']['wall_seconds']),
 started_closed_DATA_audit_cohort=dispatch('branch-ns-cpair-full-audit-cohort-win8-20261201'),
 started_Native_benchmark=dispatch('console-parallel-1-2-4-7-win14-20261201'),
 Native_benchmark_levels=[1,2,4,7],Native_benchmark_terminal_observed=False,
 old_results_not_retrained=True,scientific_matrix_not_completed=True,scientific_verdict=None)
dest=R/'Docs/StructTrain/TimeLearner/ParallelExecutionCapacityGrowth-20261201.json'
print(json.dumps(write_json_record(dest,out,output_root=dest.parent)['file']))
