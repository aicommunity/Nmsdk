from pathlib import Path
import json,os,sys,datetime,hashlib,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']);sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
def remote_result(name):
 value=json.loads((T/('tl-cycle-'+name+'-20261130.json')).read_bytes());assert value['rc']==0;return json.loads(value['stdout'])
j='branch-rs-balanced-short16-parallel4-jump12-20261201';q=json.loads((T/(j+'-controls')/'request.json').read_bytes())
receipt=dict(kind='timelearner_parallel_growth_followup',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),
 fleet=json.loads((T/'tl-fleet-further-parallel-20261201-a1.json').read_bytes()),
 linux_phase_samples={n:remote_result(n+'-parallel-phase-resources-20261201')for n in ['Elder','M40','Jump12','Worker4']},
 declaration_gates=remote_result('Jump12-parallel-orders-three-gates-20261201'),
 queued_request=q,queue_dispatch=remote_result(j+'-dispatch'),
 windows_benchmark=dict(path='Docs/StructTrain/TimeLearner/ParallelConsoleBenchmark-20261201.json',sha256=hashlib.sha256((R/'Docs/StructTrain/TimeLearner/ParallelConsoleBenchmark-20261201.json').read_bytes()).hexdigest()),
 queued_not_yet_Native_parallel=True,existing_source_jobs_changed=False,
 interpretation=dict(current_compute_CPU_bound_in_short_sample=True,disk_capacity_is_a_separate_batch_constraint=True,whole_export_or_audit_memory_not_inferred_from_current_RSS=True,sample_is_not_a_full_IO_benchmark=True,all_6_hosts_already_active=True,parallel_growth_requires_closed_predecessor_and_real_full_batch_reservation=True),
 scientific_mode_matrix_complete=False,scientific_verdict=None)
dest=R/'Docs/StructTrain/TimeLearner/ParallelGrowthFollowup-20261201.json';print(json.dumps(write_json_record(dest,receipt,output_root=dest.parent)['file']))
