from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');r={}
for j in ['M40-three-GenNs-search-policies-original-Train-archive-20261130-r2','Gen-Ns-fixed-rejected-geometry-upper-counts-M40-20261130']:
 O=B/'readbacks'/j;r[j]={n:json.loads((O/n).read_bytes())for n in ['failure.json','terminal.json']if(O/n).exists()};r[j]['journal']=subprocess.run(['journalctl','--user','-u','timelearner-'+j,'--no-pager','-n','12','-o','cat'],text=True,capture_output=True).stdout
print(json.dumps(r))
'''
print(remote('M40-policy-archive-and-upper-count-start','17',s))
