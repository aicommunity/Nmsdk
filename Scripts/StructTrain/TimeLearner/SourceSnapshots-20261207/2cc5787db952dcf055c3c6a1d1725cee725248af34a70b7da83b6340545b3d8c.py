from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s12='''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('/home/user/Nmsdk-experiments');sys.dont_write_bytecode=True;sys.path.insert(0,str(B/'operators/runtime-transition-policy-adadefa6c125-20261202'))
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders import verify_closed_limits
j='Jump12-native-lifecycle-storage-roundtrip49-20261202';C=B/'requests'/j;O=B/'readbacks'/j;q=json.loads((C/'request.json').read_bytes());terminal=json.loads((O/'terminal.json').read_bytes());assert terminal['tests']==49 and terminal['execution']=='completed'and terminal['assertion_status']=='passed';rows=[]
for row in terminal['groups']:
 name=row['group'];P=O/name;expected=q['groups'][name]['expected_test_ids'];v=audit_junit(P/'gate/native.xml',expected,full_names=True);assert v['assertion_status']=='passed'
 for k in ['result','junit']:assert file_record(Path(row[k]['path']))==row[k]
 for p,memory in [(P/'controller/contained',q['worker_memory_bytes']),(P/'gate/process/contained',q['native_memory_bytes'])]:verify_closed_limits(p,inspect(p),memory)
 process=json.loads((P/'gate/process/result.json').read_bytes());assert process['runtime_provenance']=='loaded_files_captured'and process['all_processes_closed'];rows.append(dict(group=name,junit=v,junit_record=file_record(P/'gate/native.xml'),gate_result=file_record(P/'gate/result.json'),Python_and_Native_closed=True,actual_bound_limits_verified=True,loaded_files_captured=True))
rt=json.loads(Path(q['runtime']['path']).read_bytes());assert source_closure(Path(q['source_root']))==rt['source_closure']
r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),kind='timelearner_native_lifecycle49_closed_acceptance',request=file_record(C/'request.json'),terminal=file_record(O/'terminal.json'),tests=49,groups=rows,source_root_commit=rt['source_closure']['root']['head'],PulseLib=rt['source_closure']['Libraries/Nmsdk-PulseLib']['head'],original_source_and_runtime_unchanged=True,whole_plan_phase_accepted=False,scientific_Train=False)
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0'in r['unit']
j='Jump12-ClassicNs-pair48-independent-reader-20261202';O=B/'readbacks'/j;reader={}
for n in ['failure.json','terminal.json','analysis-completed.json','figures-failure.json']:
 p=O/n
 if p.exists():
  v=json.loads(p.read_bytes());reader[n]=v if n!='analysis-completed.json'else {k:x for k,x in v.items()if k!='cases'}
reader['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True);r['Ns48_reader_status']=reader
print(json.dumps(r))'''
s17='''from pathlib import Path
import json,datetime,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');j='classic-rs-balanced-short16-parallel4-refresh-m40-20261202';M=B/'readbacks'/j;r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),rows=[])
for n in ['progress.json','failure.json','terminal.json']:
 p=M/n
 if p.exists():r[n]={k:x for k,x in json.loads(p.read_bytes()).items()if k!='cases'}
for p in sorted(M.glob('*-result.json')):
 v=json.loads(p.read_bytes());r['rows'].append(dict(case_id=v['case_id'],counts={k:v['counts'][k]for k in ['TP','FP','FN','TN']},target_early=v['timing']['target_trials_with_before_last_output'],target_late=v['timing']['target_trials_with_at_or_after_last_output']))
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(r))'''
with concurrent.futures.ThreadPoolExecutor(2)as e:
 fs={e.submit(remote,'native49-reaudit-and-Ns48','12',s12,timeout=55):'native49',e.submit(remote,'runtime5-science-outcomes','17',s17):'M40-runtime5-outcomes'}
 for f in concurrent.futures.as_completed(fs):
  name=fs[f];r=f.result();(T/('tl-'+name+'-proof-20261202.json')).write_text(json.dumps(r,indent=2),'utf8')
  if name=='native49':print(json.dumps(dict(name=name,tests=r['tests'],groups=[dict(group=x['group'],junit=x['junit'])for x in r['groups']],reader=r['Ns48_reader_status'])))
  else:print(json.dumps({name:r}))
