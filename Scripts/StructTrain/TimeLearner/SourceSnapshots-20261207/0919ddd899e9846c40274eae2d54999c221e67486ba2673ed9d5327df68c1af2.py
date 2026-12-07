from pathlib import Path
import os,sys,json,ast,hashlib,base64,subprocess
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
tree=ast.parse((T/'tl-Elder-two-ClassicNs-Train-primaries-20261203.py').read_text('utf8'));loop=next(n for n in tree.body if isinstance(n,ast.For));s=ast.literal_eval(next(n.value for n in loop.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='s'for v in n.targets)));w=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='w'for v in n.targets)));ast.parse(s,feature_version=(3,10));ast.parse(w,feature_version=(3,10))
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');progress=json.loads((R/'StructuralInhibitionScientificProgress-20261203.json').read_bytes())['scientific_cases'];specs=[]
for case in('Classic-Rs-Gen-next_segment','Classic-Rs-Gen-both'):
 source=progress[case]['execution_job_id'];matches=[]
 for p in T.glob('Elder-inhibition-ClassicRs-*-full-audit-20261203*-controls/request.json'):
  aq=json.loads(p.read_bytes())
  if str(aq.get('source','')).endswith('/'+source):matches.append(p)
 assert len(matches)==1,(case,source,[str(p)for p in matches]);specs.append(dict(case_id=case,source_job=source,audit_job=matches[0].parent.name.removesuffix('-controls')))
job='Elder-inhibition-ClassicRs-NextSeg-Both-Train-primaries-20261204-r1';D=T/(job+'-controls');D.mkdir();cases=[]
for spec in specs:
 sq=json.loads((T/(spec['source_job']+'-controls')/'request.json').read_bytes());aq=json.loads((T/(spec['audit_job']+'-controls')/'request.json').read_bytes());proof=remote(job+'-'+spec['case_id']+'-origin','17','CONFIG='+repr(sq)+'\n'+s)
 raw=base64.b64decode(proof.pop('runtime_base64'),validate=True);assert len(raw)==proof['runtime_record']['size']and hashlib.sha256(raw).hexdigest()==proof['runtime_record']['sha256'];(D/(spec['case_id']+'-runtime.json')).write_bytes(raw);(D/(spec['case_id']+'-origin.json')).write_text(json.dumps(proof,indent=2)+'\n','utf8')
 for role,name in [('source',spec['source_job']),('audit',spec['audit_job'])]:subprocess.run(['git','-C',str(T/(name+'-controls')),'bundle','create',str(D/(spec['case_id']+'-'+role+'-controls.bundle')),'--all'],check=True,capture_output=True)
 cases.append(dict(**spec,audit_root=aq['base']+'/readbacks/'+spec['audit_job'],source_outcome=proof['training_outcome'],source_completed_boundary=proof['completed_boundary'],source_model_revision=proof['model_revision']))
(D/'worker.py').write_bytes(w.encode());q=json.loads((T/'Elder-inhibition-ClassicNs-NextSeg-SegEI-Train-primaries-20261203-r2-controls/request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,cases=cases,worker_sha256=hashlib.sha256(w.encode()).hexdigest());q.pop('preserved_preparation_refusal',None)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('11',q['base'],job,D,memory=2*1024**3,wall=7800);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,cases=specs)))
