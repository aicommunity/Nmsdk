from pathlib import Path
import subprocess,os,json,ast,sys
T=Path(os.environ['TEMP']);phase=sys.argv[1];assert phase in('plan','apply')
source='tl_plan_archived_server_model_caches_20261206.py'if phase=='plan'else'tl_apply_archived_server_model_caches_20261206.py'
m=ast.parse((T/source).read_text('utf-8-sig'));S=next(ast.literal_eval(n.value)for n in m.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='S'for t in n.targets))
x=json.loads((T/'tl-cleanup-12-readback-candidates-20261206.json').read_bytes());actor=x['actors'][0]
s=S.replace('BASE',repr('/home/user/Nmsdk-experiments')).replace('ACTOR',repr(actor)).replace('HOST',repr('12'))
if phase=='plan':s=s.replace('INPUTS',repr(json.loads(x['stdout'])['manifests']))
else:
 v=json.loads(json.loads((T/'tl-cleanup-12-archive-backed-readback-plan-20261206.json').read_bytes())['stdout']);s=s.replace('PLAN_SHA',repr(v['plan_sha256']))
ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','user@10.245.1.12','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=1500)
n='tl-cleanup-12-archive-backed-readback-plan-20261206.json'if phase=='plan'else'tl-cleanup-12-readback-cache-deletion-result-20261206.json'
(T/n).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-2500:],p.stderr[-1500:])
