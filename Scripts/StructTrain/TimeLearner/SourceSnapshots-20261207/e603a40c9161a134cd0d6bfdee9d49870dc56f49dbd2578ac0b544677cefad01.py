from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
p=PAYLOAD;B=Path(p['base']);j='COn-Train-actual-Test-complete-primary-'+p['ip']+'-20261130';O=B/'readbacks'/j;r={}
if(O/'failure.json').is_file():r['failure']=json.loads((O/'failure.json').read_bytes())
r['journal']=subprocess.check_output(['journalctl','--user','-u','timelearner-'+j+'.service','--no-pager','-n','16','-o','cat'],text=True);print(json.dumps(r))
'''
for ip,b in [('17','/media/user/Data/TimeLearnerRefactor'),('12','/home/user/Nmsdk-experiments')]:
 r=remote('COn-primary-first-failure-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,ip=ip))));print(ip,r['journal'][-1600:])
