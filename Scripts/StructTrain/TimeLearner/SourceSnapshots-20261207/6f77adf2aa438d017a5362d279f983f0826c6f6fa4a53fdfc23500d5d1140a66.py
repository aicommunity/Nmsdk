from pathlib import Path
import subprocess,json,os
source=Path('C:/Projects/TimeLearnerWorker/source-terminal-physical-data8-win-a1')
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
rows=[]
for relative in ('','Rdk','Bin','Libraries/Nmsdk-PulseLib'):
    repo=source/relative
    if not (repo/'.git').exists():continue
    row={'role':relative or 'root'}
    for label,args in [('head',['rev-parse','HEAD']),('status',['status','--porcelain','--untracked-files=all','--ignore-submodules=all'])]:
        p=subprocess.run(['git','-C',str(repo),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
        row[label]=dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8',errors='replace')[:2500],stderr=p.stderr.decode('utf-8',errors='replace')[:2500])
    rows.append(row)
print(json.dumps(dict(source=str(source),rows=rows,build_started=(Path('C:/Projects/TimeLearnerWorker/jobs/windows-terminal-physical-data8-sdk-build-a1')).exists())))
