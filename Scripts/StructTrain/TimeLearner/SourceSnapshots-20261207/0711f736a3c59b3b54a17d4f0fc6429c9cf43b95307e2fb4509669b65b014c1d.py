import subprocess,json
s='''from pathlib import Path
import json,subprocess
O=Path('/media/user/Data/TimeLearnerRefactor/maintenance/Data4Consolidation-20261206-a1')
print(json.dumps(dict(progress=json.loads((O/'Data4-discovery/progress.json').read_bytes())if(O/'Data4-discovery/progress.json').exists()else None,failure=json.loads((O/'Data4-discovery/failure.json').read_bytes())if(O/'Data4-discovery/failure.json').exists()else None,actor=str(O))))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=30)
print(p.returncode,p.stdout[-2500:],p.stderr[-1000:])
