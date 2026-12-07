from pathlib import Path
import os,sys,json,concurrent.futures,base64,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s4='''from pathlib import Path
import json,base64,hashlib
B=Path('/home/user/Nmsdk-experiments');C=B/'requests/Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201';P=B/'readbacks/Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201/tau_h0_cquarter/train/native/job.json';raw=P.read_bytes();assert len(raw)==942388 and hashlib.sha256(raw).hexdigest()=='b8358d71af76fcf3b342507d27ff8b0717f71b5ca97b853861021e2e68362994';out=dict(source=dict(path=str(P),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),cold_job_base64=base64.b64encode(raw).decode(),control_files=[p.name for p in C.iterdir()if p.is_file()]);d=C/'declaration.json'
if d.is_file():
 declaration=json.loads(d.read_bytes());p={r['id']:r for r in declaration['profiles']};a=p['asymrm_c1nf']['recipe'];b=p['tau_h0_cquarter']['recipe'];import copy;left=copy.deepcopy(a);right=copy.deepcopy(b);left.pop('name');right.pop('name');capacities=[]
 for role in ['excChannel','inhChannel']:capacities.append(dict(role=role,left=left['body'][role].pop('capacity'),right=right['body'][role].pop('capacity')))
 out['matched_recipe_check']=dict(only_body_capacitance_differed=left==right,capacities=capacities,declaration_sha256=hashlib.sha256(d.read_bytes()).hexdigest())
print(json.dumps(out))
'''
se='''from pathlib import Path
import json,subprocess,shutil
B=Path('/home/user/timelearner-refactor');actor=B/'operators/generated-json-197819aee79e-20261201';r=B/'readbacks/Elder-portable-Pulse0d-SDK-prepare-20261130/Console-runtime.json';out=dict(actor=str(actor),actor_exists=actor.is_dir(),runtime=str(r),runtime_exists=r.is_file(),root_free=shutil.disk_usage(B).free,data_free=shutil.disk_usage('/mnt/disk2tb/Nmsdk-StructTrainExpData').free,registries=[p.name for p in B.glob('resource-reservations*.sqlite3')],dependency_state=subprocess.check_output(['systemctl','--user','show','timelearner-Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8.service','-p','MainPID','-p','InvocationID','-p','ActiveState'],text=True))
if actor.is_dir():out['actor_commit']=subprocess.check_output(['git','-C',str(actor),'rev-parse','HEAD'],text=True).strip()
if r.is_file():
 import hashlib;raw=r.read_bytes();rt=json.loads(raw);out['runtime_record']=dict(path=str(r),size=len(raw),sha256=hashlib.sha256(raw).hexdigest());out['runtime_source']=rt['source_closure'];out['executable']=rt['executable']
p=B/'readbacks/Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8/progress.json'
if p.is_file():out['progress']=json.loads(p.read_bytes())
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 f4=pool.submit(remote,'Worker4-Ns-coupled-source-20261201','4',s4,timeout=60);fe=pool.submit(remote,'Elder-Ns-coupled-readiness-20261201','11',se,timeout=60)
 for name,f in [('Worker4',f4),('Elder',fe)]:
  try:
   v=f.result();print(json.dumps(dict(worker=name,readback={k:x for k,x in v.items()if k!='cold_job_base64'})))
  except Exception as e:print(json.dumps(dict(worker=name,error=repr(e))))
