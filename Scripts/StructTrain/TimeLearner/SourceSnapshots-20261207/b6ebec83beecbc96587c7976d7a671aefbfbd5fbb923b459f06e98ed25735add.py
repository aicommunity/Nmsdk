import subprocess,json
s='''from pathlib import Path
import json,shutil,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/storage-cleanup-static-duplicates-20261206-a1';J=O/'apply-journal.jsonl'
n=0;last=None
if J.exists():
 with J.open()as f:
  for l in f:
   x=json.loads(l);last=x.get('event');n+=x.get('event')=='unlinked'
print(json.dumps(dict(journal_exists=J.exists(),removed=n,last_event=last,result_exists=(O/'apply-result.json').is_file(),free_GiB=round(shutil.disk_usage(B).free/1024**3,3),python=[l for l in subprocess.check_output(['ps','-eo','pid=,etimes=,comm='],text=True).splitlines()if'python'in l][:15])))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=40)
print(p.returncode,p.stdout,p.stderr[-800:])
