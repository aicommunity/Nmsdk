from pathlib import Path
import subprocess,os,json
T=Path(os.environ['TEMP'])
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','du -x -B1 -s /media/user/Data/.Trash-1000'],capture_output=True,text=True,encoding='utf8',timeout=160)
(T/'tl-data4-trash-size-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-1200:],p.stderr[-1200:])
