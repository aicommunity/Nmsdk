import subprocess,os,json,sys
from pathlib import Path
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');P=Path('E:/Science-Repo/pulselib-classic-stale-routing-20261204')
head=subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip()
subprocess.run(['git','-C',str(R),'update-index','--cacheinfo','160000',head,'Libraries/Nmsdk-PulseLib'],check=True)
print(json.dumps(dict(prepared_gitlink=head,source_worktree_missing_preserved=True)))
print(json.dumps([p.name for p in T.iterdir() if p.is_dir()and ('H1-native-SDK' in p.name or 'h1-ownership' in p.name)and p.name.endswith('controls')]))
sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,subprocess,shutil
from pathlib import Path
r=dict(host=subprocess.check_output(['hostname'],text=True).strip(),home_free=shutil.disk_usage('/home/user').free)
p=Path('/home/user/Nmsdk');r['root']=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip();r['status']=subprocess.check_output(['git','-C',str(p),'status','--porcelain','--untracked-files=no'],text=True)
r['caches']=[str(x) for root in [Path('/home/user/Nmsdk-builds'),Path('/home/user/timelearner-refactor'),Path('/home/user/TimeLearnerSdkBuilds')]if root.exists()for x in root.glob('*/build/CMakeCache.txt')]
r['home_names']=[x.name for x in Path('/home/user').iterdir()if any(v in x.name.lower()for v in ['nmsdk','timelearner'])]
print(json.dumps(r))
'''
r=remote('Worker4-corrected-routing-SDK-preparation-20261204','4',s,timeout=50);(T/'tl-Worker4-routing-SDK-inventory-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
