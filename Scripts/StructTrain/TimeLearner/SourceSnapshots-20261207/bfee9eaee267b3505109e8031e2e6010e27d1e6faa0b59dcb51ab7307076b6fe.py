from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');j='M40-published-temporal-report-cache-20261130';O=B/'readbacks'/j;v={n:json.loads((O/n).read_bytes())for n in ['failure.json','terminal.json']if(O/n).is_file()};v['journal']=subprocess.check_output(['journalctl','--user','-u','timelearner-'+j+'.service','-n','6','--no-pager','-o','cat'],text=True)[-2200:];print(json.dumps(v))
'''
print(json.dumps(remote('M40-temporal-shared-cache-first-attempt-diagnosis','17',s))[:3500])
