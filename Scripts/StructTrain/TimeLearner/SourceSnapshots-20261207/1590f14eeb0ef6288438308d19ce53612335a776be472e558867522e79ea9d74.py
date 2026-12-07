from pathlib import Path
import subprocess,os,json
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor')
a=[]
for p in [Path('/home/user/Nmsdk'),*(B/'operators').glob('*')]:
 f=p/'Scripts/StructTrain/TimeLearner/static_archive_cleanup.py';g=p/'Scripts/StructTrain/TimeLearner/generated_metadata.py'
 if f.is_file()and g.is_file():
  h=subprocess.run(['git','hash-object',str(f)],capture_output=True,text=True).stdout.strip()
  if h=='fc2c3147d3d923a629acdf73ced065bef333a2fd':a.append(str(p))
print(json.dumps(a[:6]))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=s,capture_output=True,text=True,timeout=40)
print(p.returncode,p.stdout,p.stderr[-800:])
