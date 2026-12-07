from pathlib import Path
import os,sys,json,ast,hashlib,concurrent.futures,importlib.util
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import control_dispatch
spec=importlib.util.spec_from_file_location('next_inhibition',T/'tl-next-inhibition-evaluations-20261203.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old="rt=json.loads(Path(sourceq['runtime']['path']).read_bytes());"
new="runtime_source=B/'controls'/b['source_job']/'console-runtime.json';assert file_record(runtime_source)['sha256']==sourceq['runtime_sha256'];rt=json.loads(runtime_source.read_bytes());"
assert m.worker.count(old)==1
m.worker=m.worker.replace(old,new)
ast.parse(m.worker,feature_version=(3,10))

def windows(ip):
 q=dict(m.configs[0 if ip=='14' else 1]);q['restore_actor']=False
 if ip=='14':q.update(source_job='Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1',role='Branch-Ns-Preinh2_5-both',job_id='win14-inhibition-branchns-preinh-both-recognition-20261203-r1')
 else:q.update(source_job='Win8-inhibition-Branch-Rs-Gen-segei-20261203-r1',role='Branch-Rs-Gen-segment_ei',job_id='win8-inhibition-branchrs-segei-recognition-20261203-r1')
 return dict(ip=ip,recognition=m.one(q))

def linux17():
 prior=T/'M40-inhibition-Classic-Ns-Gen-segei-20261203-r1-controls'
 job='M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1';D=T/(job+'-controls');D.mkdir()
 q=json.loads((prior/'request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,case_ids=['Classic-Ns-Preinh2_5-both'],metadata_output=q['registry_root']+'/readbacks/'+job,primary_output='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/'+job)
 q['prior_case_closed']='M40-inhibition-Classic-Ns-Gen-segei-20261203-r1: terminal and unit MainPID=0; full audit and recognition separately pending'
 q['new_cold_Train']=True;q['not_a_repeat_Train']=True
 (D/'worker.py').write_bytes((prior/'worker.py').read_bytes());q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
 (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 r=control_dispatch('17',q['control_root'],job,D,memory=4*1024**3,wall=43800,cpu_quota_percent=100)
 (T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 return dict(ip='17',Train=r,case_id=q['case_ids'][0])

if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
  for f in concurrent.futures.as_completed([ex.submit(windows,'14'),ex.submit(windows,'8'),ex.submit(linux17)]):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
