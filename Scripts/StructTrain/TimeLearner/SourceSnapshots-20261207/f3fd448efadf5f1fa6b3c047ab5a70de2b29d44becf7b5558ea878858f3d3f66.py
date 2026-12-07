from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
envelope=json.loads((T/'tl-cycle-Jump12-actual-parallel-cohort-20261201-20261130.json').read_bytes());assert envelope['rc']==0;v=json.loads(envelope['stdout'])
natives=[x for x in v['groups']if '/run/process/contained'in x['path']and x['proc']['identity_live']]
assert len(natives)==2 and v['declared_conditions']==16 and v['lease_demands']==dict(slots=1,memory_bytes=14*1024**3,disk_bytes=12*1024**3)
dest=R/'Docs/StructTrain/TimeLearner/ParallelGrowthNativePairStarted-20261201.json';print(json.dumps(write_json_record(dest,dict(kind='timelearner_parallel_actual_native_pair_started',schema_version=1,observation=v,source_worker_commit='c7a76395696a0cf5d6baeb00b016ce01ad1ca768',previous32_completed_receipt='BranchRsCadence32Complete-20261201.json',actual_live_Native=2,four_processes_not_yet_admitted=True,completed_parallel_cases_not_yet_observed=True,stale_waiting_progress_is_not_the_actual_process_inventory=True,scientific_verdict=None),output_root=dest.parent)['file']))
