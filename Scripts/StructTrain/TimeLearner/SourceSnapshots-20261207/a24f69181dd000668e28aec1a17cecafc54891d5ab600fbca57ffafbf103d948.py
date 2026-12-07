from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
tree=ast.parse((T/'tl-M40-last-BranchRs-Off-20261203.py').read_text('utf8'))
assign=next(n for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='s'for v in n.targets))
s=ast.literal_eval(assign.value)
for before,after in [('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203','/home/user/Nmsdk-experiments/operators/inhibition-launch-cd04b86193cd-20261203'),('M40-inhibition-Branch-Ns-Gen-off-20261203-r1','Jump12-inhibition-Classic-Ns-Gen-off-20261203-r1'),('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203','/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/Jump12-structural-inhibition-H1-20261203'),('/media/user/Data/TimeLearnerRefactor/readbacks','/home/user/Nmsdk-experiments/readbacks')]:
 assert before in s;s=s.replace(before,after)
ast.parse(s,feature_version=(3,10));proof=remote('Jump12-ClassicNs-Off-source-closed-before-audit','12',s)
(T/'tl-Jump12-ClassicNs-Off-source-closed-before-audit-20261203.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
closed=json.loads((T/'tl-finite20-current-11-20261203.json').read_bytes())['Elder-inhibition-BranchNs-Off-retained-full-audit-20261203-r1'];assert closed['terminal.json']['full_native_Train_audit_passed']and'MainPID=0\n'in closed['unit']
old=T/'Elder-inhibition-ClassicNs-SegEI-retained-full-audit-20261203-r1-controls';q=json.loads((old/'request.json').read_bytes());job='Elder-inhibition-ClassicNs-Off-retained-full-audit-20261203-r1';D=T/(job+'-controls');D.mkdir();w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
q.update(job_id=job,unit='tl-'+job,source=proof['binding']['source'],source_binding=proof['binding'],source_training_outcome=proof['training_outcome'],source_completed_boundary=proof['completed_boundary'],worker_sha256=hashlib.sha256(w).hexdigest())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('11',q['base'],job,D,memory=6*1024**3,wall=7500)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
