import subprocess,json
s='''from pathlib import Path
import json,subprocess
O=Path('/home/user/Nmsdk-experiments/readbacks/storage-cleanup-archived-model-caches-20261206-a1')
print(json.dumps(dict(output_files=[p.name for p in O.iterdir()],python=[l for l in subprocess.check_output(['ps','-eo','pid=,etimes=,comm='],text=True).splitlines()if'python'in l][:15])))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.4','python3 -B -'],input=s,capture_output=True,text=True,timeout=30)
print(p.returncode,p.stdout,p.stderr[-800:])
