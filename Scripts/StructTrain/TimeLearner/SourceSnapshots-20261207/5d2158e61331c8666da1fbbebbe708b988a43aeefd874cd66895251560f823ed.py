from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/split-output-archive-55405cc0632a-20261202'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders import verify_closed_limits
from Scripts.StructTrain.TimeLearner.native_acceptance_worker import observed_junit
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
O=B/'readbacks/Jump12-recorded-export-cost5-native12GiB-20261202';terminal=json.loads((O/'terminal.json').read_bytes());rows=[]
assert terminal['execution']=='completed'and terminal['all_owned_native_groups_closed']and len(terminal['phases'])==5
for phase in ['Parse','PrepareImport','History','ActualGraph','Serialize']:
 P=O/phase;G=P/'gate';v=json.loads((G/'result.json').read_bytes());assert v['validity']=='valid'and v['assertion_status']=='passed'
 ids,failed,skipped=observed_junit(G/'native.xml');assert ids==['NativeRecordedRecoveryArchive/ElderExportCost'+phase]and not failed and not skipped
 state=inspect(G/'process/contained');verify_closed_limits(G/'process/contained',state,12*1024**3)
 log=G/'native'/('elder-export-cost-'+phase+'.jsonl');events=[json.loads(line)for line in log.read_text().splitlines()if line]
 assert events[-1]['phase']=='process'and events[-1]['edge']=='completed'and all(e['model_ticks_executed']==0 and e['new_training']is False for e in events)
 operations=[dict(phase=e['phase'],details=e['details'])for e in events if e['edge']=='leave'and 'wall_seconds'in e['details']]
 rows.append(dict(phase=phase,result=file_record(G/'result.json'),junit=file_record(G/'native.xml'),observed_ids=ids,failed=failed,skipped=skipped,log=file_record(log),closed=state['all_processes_closed'],binding=state['binding'],bound_kernel_limits=json.loads((G/'process/contained/limits-readback.json').read_bytes()),elapsed_seconds=events[-1]['elapsed_seconds'],max_observed_cgroup_peak_bytes=max(int(e['memory']['memory.peak'])for e in events if e['memory'].get('memory.peak','').isdigit()),operation_times=operations,data_inputs_after=file_record(G/'data-inputs-after.json')))
pool=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();assert pool['reserved']['slots']==0
print(json.dumps(dict(terminal=file_record(O/'terminal.json'),phases=rows,Main_reserved=pool['reserved'],new_Train=False,cold_export_peak_measured=False)))
'''
r=remote('verify-export-cost5-20261202','12',s,timeout=45)
(T/'tl-recorded-export-cost5-verified-20261202.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(dict(phases=[dict(phase=p['phase'],closed=p['closed'],elapsed_seconds=p['elapsed_seconds'],max_observed_cgroup_peak_bytes=p['max_observed_cgroup_peak_bytes'],operation_times=p['operation_times'])for p in r['phases']],Main_reserved=r['Main_reserved'],new_Train=False)))
