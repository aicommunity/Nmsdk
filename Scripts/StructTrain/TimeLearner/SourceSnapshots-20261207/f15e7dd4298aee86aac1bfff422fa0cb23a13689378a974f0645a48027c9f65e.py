from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');j='M40-three-GenNs-search-policies-original-Train-archive-20261130';O=B/'readbacks'/j;print(json.dumps(dict(output_exists=O.exists(),documents={n:json.loads((O/n).read_bytes())for n in ['failure.json','terminal.json']if(O/n).exists()},journal=subprocess.run(['journalctl','--user','-u','timelearner-'+j,'--no-pager','-n','22','-o','cat'],capture_output=True,text=True).stdout)))
'''
print(remote('M40-three-policy-archive-initial-state','17',s))
