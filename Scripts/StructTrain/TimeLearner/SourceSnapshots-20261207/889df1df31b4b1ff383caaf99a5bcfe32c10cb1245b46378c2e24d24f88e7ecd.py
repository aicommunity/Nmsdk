from pathlib import Path
import os,sys,json,subprocess,ast
T=Path(os.environ['TEMP']).resolve();data=json.loads((T/'tl-gallery40-QA-selection-20261203.json').read_bytes());images=[f for i,s in enumerate(data['selections'])for j,f in enumerate(s['selected'])if i==0 or j==0];index=int(sys.argv[1]);q=images[index]
s='from pathlib import Path\nimport json,base64,hashlib\nf='+repr(q)+'\nb=Path(f["path"]).read_bytes()\nassert len(b)==f["size"]and hashlib.sha256(b).hexdigest()==f["sha256"]\nprint(json.dumps(dict(path=f["path"],sha256=f["sha256"],image=base64.b64encode(b).decode())))\n';ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.4','python3 -B -'],input=s,text=True,encoding='utf8',capture_output=True,timeout=55)
if p.returncode:raise RuntimeError(p.stderr)
sys.stdout.write(p.stdout)
