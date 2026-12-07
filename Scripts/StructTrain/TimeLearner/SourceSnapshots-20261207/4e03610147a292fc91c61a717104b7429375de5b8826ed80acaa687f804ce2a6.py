from pathlib import Path
import os,sys,json,ast,hashlib,base64,subprocess
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
tree=ast.parse((T/'tl-Elder-two-ClassicNs-Train-primaries-20261203.py').read_text('utf8'));loop=next(n for n in tree.body if isinstance(n,ast.For));s=ast.literal_eval(next(n.value for n in loop.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='s'for v in n.targets)));w=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='w'for v in n.targets)))
old="'/mnt/disk4tb/TimeLearnerRefactor/readbacks/'+M.name";assert s.count(old)==1;s=s.replace(old,"CONFIG['metadata_receiver']")
point="print(json.dumps(dict(source_job=CONFIG['job_id']";assert s.count(point)==1;s=s.replace(point,"""carrier={}
assert not roots['source-controller']['links']
for name in roots['source-controller']['files']:
 path=M/name;record=file_record(path);content=path.read_bytes();assert file_record(path)==record and len(content)==record['size'];carrier[name]=dict(record=record,base64=base64.b64encode(content).decode())
"""+point)
old='runtime_base64=base64.b64encode(raw).decode()';assert s.count(old)==1;s=s.replace(old,old+',controller_carrier=carrier');ast.parse(s,feature_version=(3,10));ast.parse(w,feature_version=(3,10))
specs=[dict(case_id='Classic-Ns-Gen-off',source_job='Jump12-inhibition-Classic-Ns-Gen-off-20261203-r1',audit_job='Elder-inhibition-ClassicNs-Off-retained-full-audit-20261203-r1'),dict(case_id='Classic-Rs-Gen-off',source_job='Jump12-inhibition-Classic-Rs-Gen-off-20261203-r1',audit_job='Elder-inhibition-ClassicRs-Off-retained-full-audit-20261203-r1')]
job='Elder-inhibition-Classic-Off-Train-primaries-20261203-r1';D=T/(job+'-controls');D.mkdir();cases=[];base='/home/user/timelearner-refactor'
for spec in specs:
 sq=json.loads((T/(spec['source_job']+'-controls')/'request.json').read_bytes());aq=json.loads((T/(spec['audit_job']+'-controls')/'request.json').read_bytes());sq['metadata_receiver']=base+'/requests/'+job+'/'+spec['case_id']+'-source-controller';proof=remote(job+'-'+spec['case_id']+'-origin','12','CONFIG='+repr(sq)+'\n'+s)
 for name,row in proof.pop('controller_carrier').items():
  raw=base64.b64decode(row['base64'],validate=True);rec=row['record'];assert len(raw)==rec['size']and hashlib.sha256(raw).hexdigest()==rec['sha256'];p=D/(spec['case_id']+'-source-controller')/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 raw=base64.b64decode(proof.pop('runtime_base64'),validate=True);assert len(raw)==proof['runtime_record']['size']and hashlib.sha256(raw).hexdigest()==proof['runtime_record']['sha256'];(D/(spec['case_id']+'-runtime.json')).write_bytes(raw);proof['metadata_transport']='Exact closed controller files transferred through this declared control Git; original paths and original sizes retained. Receiver times are not original filesystem timestamps.';(D/(spec['case_id']+'-origin.json')).write_text(json.dumps(proof,indent=2)+'\n','utf8')
 for role,name in [('source',spec['source_job']),('audit',spec['audit_job'])]:subprocess.run(['git','-C',str(T/(name+'-controls')),'bundle','create',str(D/(spec['case_id']+'-'+role+'-controls.bundle')),'--all'],check=True,capture_output=True)
 cases.append(dict(**spec,audit_root=aq['base']+'/readbacks/'+spec['audit_job'],source_outcome=proof['training_outcome'],source_completed_boundary=proof['completed_boundary'],source_model_revision=proof['model_revision']))
(D/'worker.py').write_bytes(w.encode());q=json.loads((T/'Elder-inhibition-ClassicNs-NextSeg-SegEI-Train-primaries-20261203-r2-controls/request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,cases=cases,worker_sha256=hashlib.sha256(w.encode()).hexdigest());q.pop('preserved_preparation_refusal',None)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('11',q['base'],job,D,memory=2*1024**3,wall=7800);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
