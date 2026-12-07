from pathlib import Path
import os, sys, json, hashlib, subprocess, ast, copy
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls,control_dispatch
def dump(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def git(*a):return subprocess.check_output(['git','-C',str(R),*a]).decode().strip()
def reader():
 job='Worker4-final-ClassicRs-AdditionalLT-full-history-audit-20261204-r1';D=T/(job+'-controls');assert not D.exists();D.mkdir()
 q=json.loads((T/'Worker4-final-ClassicNs-SymInh-full-history-audit-20261204-r1-controls/request.json').read_bytes())
 binding=json.loads((T/'tl-goal-first-LT-closed-history-bindings-20261204.json').read_bytes())
 q.update({k:binding[k]for k in('source_case','source_job','execution_file_sha256','package_file_sha256')})
 q.update(job_id=job,unit='tl-'+job,output=q['worker_root']+'/readbacks/'+job,purpose='Full production audit of actual first Classic/Rs/additional-LT cold history. Preserve InvalidObservation and every original primary group; the original new controller finished successfully with two matching strict physical snapshot reads. Shared Main12GiB/slot, no Native, Train or source mutation.')
 raw=(T/'Worker4-final-ClassicNs-SymInh-full-history-audit-20261204-r1-controls/worker.py').read_bytes();assert hashlib.sha256(raw).hexdigest()==q['worker_sha256'];(D/'worker.py').write_bytes(raw);dump(D/'request.json',q)
 p=pack_controls(D,'Declare '+job);p.update(base=q['worker_root'],job=job,memory=q['memory_bytes'])
 script='''from pathlib import Path
import base64,hashlib,json,subprocess,time
p=PAYLOAD;B=Path(p['base']);C=B/'requests'/p['job'];O=B/'readbacks'/p['job'];assert not C.exists()and not O.exists()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];C.mkdir();subprocess.run(['git','init','-q',str(C)],check=True,capture_output=True);subprocess.run(['git','-C',str(C),'index-pack','--stdin'],input=raw,check=True,capture_output=True);subprocess.run(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],check=True,capture_output=True)
q=json.loads((C/'request.json').read_bytes());assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
subprocess.run(['systemd-run','--user','--quiet','--unit='+q['unit'],'--service-type=exec','--property=MemoryMax='+str(p['memory']),'--property=MemorySwapMax=0','--property=TasksMax=128','--property=CPUQuota=100%','--property=Nice=10','--property=KillMode=control-group','--property=RuntimeMaxSec=10800','--property=TimeoutStopSec=20','--setenv=PYTHONDONTWRITEBYTECODE=1','/usr/bin/python3','-B',str(C/'worker.py'),'--controls',str(C)],check=True,capture_output=True);time.sleep(1)
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),unit=q['unit'],state=subprocess.check_output(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','InvocationID'],text=True))))
'''.replace('PAYLOAD',repr(p));ast.parse(script)
 result=remote('goal-'+job+'-dispatch','4',script);dump(T/(job+'-dispatch.json'),result);print(json.dumps(result))
def evaluate():
 job='Jump12-final-ClassicRs-SymInh-DATA4-frozen8-20261204-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir()
 q=json.loads((T/'Jump12-matched-ClassicRs-native-frozen8-20261204-r1-controls/request.json').read_bytes())
 q.update(job_id=job,unit='tl-'+job,primary_output='/home/user/TimeLearnerCadenceOutputs/'+job,primary_registry='/home/user/Nmsdk-experiments/resource-reservations.sqlite3',maximum_primary_bytes=512*1024**2,source_layout='native_physical_DATA4',source_model_revision='c119243d2714cb5176ae8742689070e6c296a1babbc7334a1047d62f3ca93140')
 q['preserved_previous_attempt']=dict(job_id='Jump12-final-ClassicRs-SymInh-DATA4-frozen8-20261204-r1',failure='collector_file_changed_during_read on newly written CIFS native inputs before any Native submission',new_attempt_change='Only local isolated output and same-filesystem Main disk accounting; sources and scientific design unchanged. Prior held capacity remains counted until explicit verified recovery.')
 q['source']=json.loads((T/'tl-goal-DATA4-exact-source-records-20261204.json').read_bytes())
 raw=(T/'tl-original-Worker4-ClassicRs-SymInh-full-history-terminal-20261204.json').read_bytes();(D/'original-full-history-audit.json').write_bytes(raw)
 C=q['base']+'/requests/'+job
 q['source']['training_audit']=dict(path=C+'/original-full-history-audit.json',size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 p='Scripts/StructTrain/TimeLearner/matched_physical_evaluation_scientific.py';raw=subprocess.check_output(['git','-C',str(R),'show','HEAD:'+p]);(D/'controller.py').write_bytes(raw);q['controller_sha256']=hashlib.sha256(raw).hexdigest();q['controller_Git']=dict(commit=git('rev-parse','HEAD'),path=p,blob=git('rev-parse','HEAD:'+p))
 q['purpose']='Actual source-bound diagnostic Test of new cold Classic/Rs/SymInh DATA4, after full accepted production training audit. Preserve original InvalidObservation; import actual graph, baseline8 and real Same-Matrix threshold confirmation8, frozen Test8, complete2s windows. No Train/retry/model repair or convergence certificate. Two negative source binding checks before Native.'
 q['source_admission_output']=q['base']+'/readbacks/'+job+'-source-admission'
 worker='''from pathlib import Path
import sys,json,copy,runpy
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
A=Path(q['source_admission_output']);assert not A.exists();A.mkdir()
pool=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3')
lease=pool.reserve(q['job_id']+'-source-admission',[dict(path=str(C),access='read'),dict(path=str(A),access='write')],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=1024**2))
try:
 module=runpy.run_path(str(C/'controller.py'));actual=module['evaluation_source'](q);assert actual[-1]['full_history_audit_bound'] is True
 checks={}
 for name,reason in [('wrong_model_revision','matched_evaluation_DATA4_history_or_model_changed'),('wrong_source_sha256','matched_evaluation_DATA4_source_bytes_changed')]:
  bad=copy.deepcopy(q)
  if name=='wrong_model_revision':bad['source_model_revision']='0'*64
  else:bad['source']['physical_DATA']['sha256']='0'*64
  try:module['evaluation_source'](bad)
  except ValueError as error:
   assert str(error)==reason,(name,str(error));checks[name]=str(error)
  else:raise AssertionError('invalid source admitted: '+name)
 write_json_record(A/'source-admission.json',dict(execution='completed',actual_source_bound=True,negative_checks=checks,new_Native_calls=0,new_Train=False),output_root=A)
finally:pool.release(lease['token'],note='DATA4 source admission closed before native evaluation')
module['run'](str(C/'request.json'))
'''
 ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());q['worker_sha256']=hashlib.sha256(worker.encode()).hexdigest();dump(D/'request.json',q)
 result=control_dispatch('12',q['base'],job,D,memory=1024**3,wall=8000);dump(T/(job+'-dispatch.json'),result);print(json.dumps(result))
if __name__=='__main__':globals()[sys.argv[1]]()
