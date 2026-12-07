from pathlib import Path
import subprocess,os,json
T=Path(os.environ['TEMP'])
s='''from pathlib import Path
import json
O=Path('/media/user/Data/TimeLearnerRefactor/maintenance/Data4Consolidation-20261206-a1')
r={}
for role in('mirror','discovery-a2'):
 p=O/role/'contained';out=O/role/'payload';r[role]=dict(result=json.loads((out/'mirror-result.json').read_bytes())if(out/'mirror-result.json').exists()else None,progress=json.loads((out/'progress.json').read_bytes())if(out/'progress.json').exists()else None,stdout=(p/'stdout.log').read_text()[-1500:]if(p/'stdout.log').exists()else'',stderr=(p/'stderr.log').read_text()[-1500:]if(p/'stderr.log').exists()else'')
print(json.dumps(r))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=30)
print(p.returncode,p.stdout[-4300:],p.stderr[-1000:])
