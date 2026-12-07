from pathlib import Path
import os,sys,json,datetime,hashlib,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']);sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
def saved(n):
 q=json.loads((T/('tl-cycle-'+n+'-20261130.json')).read_bytes());assert q['rc']==0;return json.loads(q['stdout'])
workers=[]
for n in ['Elder','M40','Jump12','Worker4']:
 v=saved(n+'-parallel-capacity-20261201');cpu={x['field']:x['data']for x in v['cpu']['lscpu']};workers.append(dict(worker=n,UTC=v['UTC'],cpu={k:cpu[k]for k in ['Model name:','CPU(s):','Core(s) per socket:','Thread(s) per core:','Socket(s):']},memory=v['memory'],disks=v['disks'],registry=v['registry'],io=saved(n+'-parallel-io-pressure-20261201')))
for n in ['Win14','Win8']:
 v=saved(n+'-parallel-capacity-20261201');workers.append(v)
D=R/'Docs/StructTrain/TimeLearner'
proof=dict(kind='timelearner_parallel_capacity_research',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=workers,source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),reviewed_sources=[file_record(R/p)for p in ['App/NeuroModelerConsole/main.cpp','Scripts/StructTrain/TimeLearner/windows_process.py','Scripts/StructTrain/TimeLearner/resource_reservations.py']],running_jobs_modified=False,parallel_native_throughput_measured=False,new_concurrency_admission_implemented=False,recommendations_are_initial_estimates=True,scientific_verdict=None)
print(write_json_record(D/'ParallelExecutionCapacity-20261201.json',proof,output_root=D)['file'])
old=saved('Elder-parallel-capacity-20261201')['extra'];live=saved('Elder-Ns-r2-live-20261201');assert live['preflight_accepted']and live['files']['declaration-tests.json']['testsRun']==4 and not live['files']['declaration-tests.json']['skipped'];g=live['owned_native_groups']['baseline-train'];assert g['execution']=='running'and not g['all_processes_closed']
q=saved('Elder-ClassicNs-quarter-length8-pair-20261201-r2-dispatch')
restart=dict(kind='timelearner_Ns_length_comparison_progress_scope_recovery',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),previous_control_commit='9cf5d5c194b643d6e12cd58dbf835075e8ba4b57',previous_failure=old['failure'],previous_preflight_results=old['process_results'],previous_training_not_started=True,fix_source_root_commit='103d6a5ee',fix='Use progress.pending.json with the existing strict JSON writer; keep atomic rename to progress.json',writer_scope_not_weakened=True,completed_balanced_predecessor_series_observations=128,new_attempt=q,current_kernel_observation=live,old_Train_repeated=False,full_scientific_acceptance=False,scientific_verdict=None)
restart['fix_source_root_commit']=subprocess.check_output(['git','-C',str(R),'rev-parse','103d6a5ee'],text=True).strip()
print(write_json_record(D/'NsLengthComparisonProgressRecovery-20261201.json',restart,output_root=D)['file'])
