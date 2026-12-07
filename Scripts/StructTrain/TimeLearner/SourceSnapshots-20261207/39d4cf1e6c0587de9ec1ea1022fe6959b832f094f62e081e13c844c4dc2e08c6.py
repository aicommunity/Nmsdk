from pathlib import Path,PurePosixPath
import os,sys,json,ast,hashlib,shutil,importlib.util,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));sys.path.insert(0,'E:/Science-Repo/nmsdk-probe-budget-boundary')
from tl_remote_api_20261130 import remote,pack_controls
from Scripts.StructTrain.TimeLearner.inhibition_launch import windows_control_assets
sp=importlib.util.spec_from_file_location('prev',T/'tl-next-inhibition-evaluations-20261203.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
def one(ip):
 if ip=='14':old=T/'Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1-controls';case='Classic-Rs-Gen-segment_ei';job='Win14-inhibition-Classic-Rs-Gen-segei-20261203-r1';closed='win14-inhibition-preinh-both-complete-primary-20261203-r1';prior='win14-inhibition-branchns-preinh-both-recognition-20261203-r1';src=prev.configs[0]
 else:old=T/'Win8-inhibition-Branch-Rs-Gen-segei-20261203-r1-controls';case='Branch-Rs-Preinh2_5-both';job='Win8-inhibition-Branch-Rs-Preinh2_5-both-20261203-r1';closed='win8-inhibition-segei-complete-primary-20261203-r1';prior='win8-inhibition-branchrs-segei-recognition-20261203-r1';src=prev.configs[1]
 check=r'''from pathlib import Path
import sys,json,ctypes
sys.dont_write_bytecode=True;B=Path(CONFIG['base']);sys.path.insert(0,str(B/'source-single-recognition-ec6877dc31d5-20261203'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();P=B/'jobs'/CONFIG['closed'];terminal=json.loads((P/'terminal.json').read_bytes());assert terminal['execution']=='completed' and terminal['validity']=='valid'
for path in [P/'owner.json',B/'controls'/CONFIG['prior']/'owner.json']:
 assert not live(api,k,json.loads(path.read_bytes())),'source controller still live'
assert not (B/'controls'/CONFIG['job']).exists() and not (B/'jobs'/CONFIG['job']).exists()
m=api.Memory();m.length=ctypes.sizeof(m);api.check(api.memory_status(ctypes.byref(m)));assert m.available_physical>=14*1024**3
print(json.dumps(dict(archive_closed=True,available_physical=m.available_physical,archive_terminal=terminal)))
'''
 pre=remote('accepted-order-next-Windows-'+ip+'-preflight',ip,'CONFIG='+repr(dict(base=src['base'],closed=closed,prior=prior,job=job))+'\n'+check,py=src['python']+' -X utf8')
 (T/('tl-accepted-order-archive-'+ip+'-20261203.json')).write_text(json.dumps(pre,indent=2)+'\n','utf8')
 D=T/(job+'-controls');D.mkdir();q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,case_id=case,prior_recognition_closed=prior,prior_archive_complete=closed,other_declared_archive_memory_bytes=0,new_cold_Train=True,not_a_repeat_Train=True)
 for key in ['prior_archive_catalogue_sha256','previous_case_not_repeated','previous_case_closed','concurrent_archive','prior_preparation_attempt']:q.pop(key,None)
 for n in ['worker.py','console-runtime.json','accepted-gate.json','start-hidden-python-task.ps1']:shutil.copyfile(old/n,D/n)
 gate=json.loads((D/'accepted-gate.json').read_bytes());ref=gate['effects'][case.replace('-Ns-','-Rs-')]['traces']['enabled0'];prefix='/mnt/disk2tb/Nmsdk-StructTrainExpData/'
 assert ref['path'].startswith(prefix);suffix=PurePosixPath(ref['path'][len(prefix):]);assert '..' not in suffix.parts
 raw=Path('//10.245.1.15/E/Nmsdk-StructTrainExpData',*suffix.parts).read_bytes();assert len(raw)==ref['size'] and hashlib.sha256(raw).hexdigest()==ref['sha256'];(D/'Linux-enabled-input0.csv').write_bytes(raw)
 (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');assets=windows_control_assets(q,D);(D/'control-assets-before-dispatch.json').write_text(json.dumps(assets,indent=2)+'\n','utf8')
 launch=json.loads((old/'launch.json').read_bytes());launch.update(task_name='TimeLearner-'+job+'-prepare',worker_script=q['base']+'/controls/'+job+'/worker.py');(D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8')
 ast.parse((D/'worker.py').read_text('utf8'),feature_version=(3,10));p=pack_controls(D,'Declare next finite inhibition Train with exact matched platform reference')
 p.update(base=q['base'],job_id=job);dispatch=prev.dispatch.replace("C=B/'controls'/(p['job_id']+'-prepare')","C=B/'controls'/p['job_id']")
 r=remote(job+'-dispatch',ip,dispatch.replace('PAYLOAD',repr(p)),py=src['python']+' -X utf8');record=dict(dispatch=r,request_sha256=hashlib.sha256((D/'request.json').read_bytes()).hexdigest(),control_assets=assets,archive_closed=pre['archive_closed'])
 (T/(job+'-dispatch.json')).write_text(json.dumps(record,indent=2)+'\n','utf8');return dict(ip=ip,case_id=case,dispatch=r)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
  for f in concurrent.futures.as_completed([ex.submit(one,'14'),ex.submit(one,'8')]):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
