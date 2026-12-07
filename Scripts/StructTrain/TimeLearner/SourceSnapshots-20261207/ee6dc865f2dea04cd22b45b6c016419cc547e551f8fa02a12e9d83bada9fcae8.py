from pathlib import Path
import os,sys,json,base64,hashlib,ast,concurrent.futures,importlib.util
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
sp=importlib.util.spec_from_file_location('prev',T/'tl-next-inhibition-evaluations-20261203.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
configs=[dict(prev.configs[0],source_template='Win14-inhibition-Branch-Ns-Gen-nextseg-20261203-r1',closed_recognition='win14-inhibition-branchns-nextseg-recognition-20261203-r2',job_id='Win14-inhibition-Branch-Ns-Gen-segei-20261203-r1',case_id='Branch-Ns-Gen-segment_ei'),dict(prev.configs[1],source_template='win8-inhibition-branch-rs-gen-both-20261203-r1',closed_recognition='win8-inhibition-branchrs-both-recognition-20261203-r2',job_id='Win8-inhibition-Branch-Rs-Gen-nextseg-20261203-r1',case_id='Branch-Rs-Gen-next_segment')]
read=r'''from pathlib import Path
import json,sys,base64
sys.dont_write_bytecode=True;p=PAYLOAD;B=Path(p['base']);A=B/'source-inhibition-science-a95ea782c641-20261203';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();O=B/'jobs'/p['closed_recognition'];t=json.loads((O/'terminal.json').read_bytes());owner=json.loads((B/'controls'/p['closed_recognition']/'owner.json').read_bytes());assert t['execution']=='completed'and t['all_native_groups_closed']and not live(api,k,owner)
m=api.Memory();m.length=__import__('ctypes').sizeof(m);api.check(api.memory_status(__import__('ctypes').byref(m)));R=B/'controls'/p['source_template'];q=json.loads((R/'request.json').read_bytes());q['accepted_Windows_build_audit']=file_record(Path(q['accepted_Windows_build_audit']['path']));files={n:base64.b64encode((R/n).read_bytes()).decode()for n in('worker.py','console-runtime.json','accepted-gate.json')};print(json.dumps(dict(request=q,files=files,available_memory_bytes=m.available_physical,closed_recognition_Test=t['tests'])))
'''
def one(src):
 r=remote(src['job_id']+'-preflight',src['ip'],read.replace('PAYLOAD',repr({k:src[k]for k in('base','source_template','closed_recognition')})),py=src['python']+' -X utf8');D=T/(src['job_id']+'-controls');D.mkdir();q=r['request'];q.update(job_id=src['job_id'],case_id=src['case_id'],prior_recognition_closed=src['closed_recognition'],other_declared_archive_memory_bytes=2*1024**3,not_a_repeat_Train=True)
 for n,raw in r['files'].items():(D/n).write_bytes(base64.b64decode(raw,validate=True))
 ast.parse((D/'worker.py').read_text('utf8'),feature_version=(3,10));assert hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');(D/'start-hidden-python-task.ps1').write_bytes(prev.starter)
 launch=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+src['job_id']+'-prepare',python_executable=src['python'],worker_script=src['base']+'/controls/'+src['job_id']+'/worker.py',worker_sha256=q['worker_sha256'],working_directory=q['actor'],controller_user=src['user'],maximum_wall_seconds=44000);(D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8')
 if r['available_memory_bytes']<16*1024**3:
  result=dict(admission='deferred_memory_with2GiB_archive_and2GiB_reserve',available_memory_bytes=r['available_memory_bytes'],job=src['job_id'],new_Train_started=False);(T/(src['job_id']+'-dispatch.json')).write_text(json.dumps(result,indent=2),'utf8');return result
 p=pack_controls(D,'Next distinct case in frozen20 inhibition block after complete prior recognition');p.update(base=src['base'],job_id=src['job_id']);script=prev.dispatch.replace("(p['job_id']+'-prepare')","p['job_id']").replace('PAYLOAD',repr(p));result=remote(src['job_id']+'-dispatch',src['ip'],script,py=src['python']+' -X utf8',timeout=55);result.update(available_memory_bytes=r['available_memory_bytes'],case_id=src['case_id'],previous_Native_groups_closed=True);(T/(src['job_id']+'-dispatch.json')).write_text(json.dumps(result,indent=2),'utf8');return result
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,s)for s in configs]):
  try:print(json.dumps(f.result()))
  except Exception as e:print(repr(e))
