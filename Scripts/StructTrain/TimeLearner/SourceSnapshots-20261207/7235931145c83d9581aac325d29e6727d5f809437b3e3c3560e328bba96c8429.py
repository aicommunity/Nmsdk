from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,collections
B=Path('/home/user/Nmsdk-experiments');J='branch-rs-balanced-short16-parallel4-jump12-20261201-r2';O=B/'readbacks'/J
sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
terminal=json.loads((O/'terminal.json').read_bytes());decl=json.loads((O/'declaration.json').read_bytes());assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['completed_cases']==16 and terminal['observations']==128
assert set(decl['cases'])=={r['case_id']for r in terminal['cases']}and len(terminal['cases'])==16
rows=[]
for r in terminal['cases']:
 mf=Path(r['native_manifest']['path']);assert file_record(mf)==r['native_manifest']and inspect(mf.parent/'process/contained')['all_processes_closed']
 assert len(r['timing']['trials'])==8
 rows.append(r)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),kind='timelearner_closed_BranchRs_balanced_short16_readback',schema_version=1,terminal=file_record(O/'terminal.json'),declaration=file_record(O/'declaration.json'),original_training_outcome=terminal['original_training_outcome'],completed_cases=16,observations=128,new_Train=False,new_threshold_selection=False,new_Native_cases=terminal['new_Native_cases'],reused_completed_cases=terminal['reused_completed_cases'],all_permutations_checked=False,higher_order_history_balanced=False,all_referenced_manifests_unchanged=True,all_Native_groups_closed=True,cases=rows,scientific_verdict=None)))
'''
v=remote('BranchRs-closed-balanced-short16-20261201','12',s,timeout=60)
def minimal(r):
 t=[t for t in r['timing']['trials']if t['label']=='target'];assert len(t)==1;t=t[0]
 return dict(case_id=r['case_id'],design=r['design'],counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},target=t)
print(json.dumps(dict(completed_cases=v['completed_cases'],terminal=v['terminal'],cases=[minimal(r)for r in v['cases']]),ensure_ascii=False))
