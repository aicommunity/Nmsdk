from pathlib import Path
import subprocess,os,json,ast
T=Path(os.environ['TEMP']);m=ast.parse((T/'tl_discover_server_readback_caches_20261206.py').read_text('utf-8-sig'));S=next(ast.literal_eval(n.value)for n in m.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='s'for t in n.targets))
s=S.replace('BASE',repr('/home/user/Nmsdk-experiments'))
s+='''\nfrom pathlib import Path
actors=[]
for p in Path('/home/user/Nmsdk-experiments/operators').glob('*'):
 if(p/'Scripts/StructTrain/TimeLearner/generated_metadata.py').is_file():actors.append(str(p))
print(json.dumps(dict(actors=actors[:6])))
'''
ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','user@10.245.1.12','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=200)
lines=p.stdout.splitlines();assert p.returncode==0,p.stderr
x=json.loads(lines[0]);actors=json.loads(lines[1]);(T/'tl-cleanup-12-readback-candidates-20261206.json').write_text(json.dumps(dict(returncode=0,stdout=lines[0],stderr=p.stderr,actors=actors['actors']),ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(host='12',files=x['files'],GiB=round(x['logical_bytes']/1024**3,3),manifests=len(x['manifests']),restores=len(x['restore_roots']),actors=actors['actors'])))
