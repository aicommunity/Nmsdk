from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('4','python3','/home/user/Nmsdk-experiments','Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r3'),('11','python3','/home/user/timelearner-refactor','Elder-inhibition-ClassicNs-SegEI-retained-full-audit-20261203-r1'),('12','python3','/home/user/Nmsdk-experiments','Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r2'),('17','python3','/media/user/Data/TimeLearnerRefactor','M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1'),('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8','C:/Projects/TimeLearnerWorker','Win14-inhibition-Classic-Rs-Gen-segei-20261203-r1'),('8','C:/Python313/python.exe -X utf8','D:/Projects/TimeLearnerWorker','Win8-inhibition-Branch-Rs-Preinh2_5-both-20261203-r1')]
script=r'''from pathlib import Path
import json,os,subprocess,datetime
B=Path(CONFIG['base']);j=CONFIG['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
O=B/('jobs'if os.name=='nt'else'readbacks')/j;row={}
for name in ['terminal.json','failure.json','progress.json','owner.json','independent-reader.json','cache-readback.json']:
 p=O/name
 if p.is_file():row[name]=json.loads(p.read_bytes())
for name in ['controller.log','worker.log','reader.log']:
 p=O/name
 if p.is_file():row[name]=p.read_text('utf8',errors='replace')[-1600:]
out['result']=row
if os.name=='nt':
 sys_actor=B/'source-inhibition-science-a95ea782c641-20261203'
 import sys;sys.dont_write_bytecode=True;sys.path.insert(0,str(sys_actor))
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 api,k=_kernel();out['controller_live']=live(api,k,row['owner.json'])if'owner.json'in row else None
else:out['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','SubState','-p','MemoryCurrent'],text=True)
print(json.dumps(out))
'''
def one(c):
 ip,py,b,j=c;r=remote('accepted-order-six-job-'+ip,ip,'CONFIG='+repr(dict(base=b,job=j))+'\n'+script,py=py)
 (T/('tl-accepted-order-six-job-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 row=r['result'];term=row.get('terminal.json',{});return dict(ip=ip,job=j,UTC=r['UTC'],unit=r.get('unit'),controller_live=r.get('controller_live'),progress=row.get('progress.json'),failure=row.get('failure.json'),terminal={k:v for k,v in term.items()if k in ['execution','validity','training_outcome','Test','case_id','complete_observations','figure_sets','cache','cache_files','new_Native_calls','full_native_Train_audit_passed','wall_seconds']},log_tail={k:v for k,v in row.items()if k.endswith('.log')})
with concurrent.futures.ThreadPoolExecutor(max_workers=6)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:4000],flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
