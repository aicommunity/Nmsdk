import subprocess,json
s='''from pathlib import Path
import json,shutil
pid=3943477;p=Path('/proc')/str(pid)
rows=[]
if p.exists():
 for f in(p/'fd').iterdir():
  try:rows.append(str(f.resolve()))
  except OSError:pass
print(json.dumps(dict(du_open_paths=rows[-8:],filesystem=__import__('subprocess').check_output(['stat','-f','-c','%T','/media/user/Data'],text=True).strip())))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=30)
print(p.returncode,p.stdout[-2000:],p.stderr[-500:])
