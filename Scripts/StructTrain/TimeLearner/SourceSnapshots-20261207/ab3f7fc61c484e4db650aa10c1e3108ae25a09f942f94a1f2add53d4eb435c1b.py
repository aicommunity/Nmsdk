from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
script=r'''
from pathlib import Path
import json,datetime,hashlib,subprocess
B=Path('D:/Projects/TimeLearnerWorker');job='classic-rs-quarter20k-group18000-cold-win8-20261202'
out={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'job':job,'directories':{},'files':{}}
for root in [B/'controls'/job,B/'jobs'/job]:
    out['directories'][str(root)]=[p.name for p in root.iterdir()] if root.is_dir() else None
    for sub in [root,root/'train',root/'train'/'native',root/'native']:
        if not sub.is_dir():continue
        for p in sub.iterdir():
            if not p.is_file():continue
            if p.name not in {'terminal.json','result.json','progress.json','exception.json','failure.json','owner.json','process-owner.json','native-train-state.json','training-summary.json','physical-audit.json'}:continue
            b=p.read_bytes();v=json.loads(b) if len(b)<131072 else None
            out['files'][str(p)]={'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'value':v}
cmd="Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|NeuroModeler' } | Select-Object ProcessId,Name,CommandLine | ConvertTo-Json -Compress"
q=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20)
out['processes']=json.loads(q.stdout) if q.returncode==0 and q.stdout.strip() else {'rc':q.returncode,'stderr':q.stderr[-1000:]}
print(json.dumps(out))
'''
r=remote('win8-closed-Train-inspect-20261202','8',script,py='C:/Python313/python.exe',timeout=50)
(T/'tl-win8-closed-Train-inspect-20261202.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(r,ensure_ascii=False))
