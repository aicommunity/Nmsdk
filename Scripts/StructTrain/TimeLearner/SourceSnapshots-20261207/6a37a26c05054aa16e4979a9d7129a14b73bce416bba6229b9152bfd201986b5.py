from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');r=[]
for name in ['M40-ClassicRs-COn-24-independent-primary-reader-20261201-r4','M40-ClassicRs-COn-24-independent-primary-reader-20261201-r5']:
 O=B/'readbacks'/name;C=B/'requests'/name;q=json.loads((C/'request.json').read_bytes());P=O/'packet/bundle.json';r.append(dict(name=name,target_exists=(O/'restored').is_dir(),bundle_exists=P.is_file(),owner=json.loads((O/'owner.json').read_bytes()),unit=q['unit'],unit_state=subprocess.check_output(['systemctl','--user','show',q['unit']+'.service','-p','LoadState','-p','MainPID','-p','ControlGroup','-p','InvocationID'],text=True)))
print(json.dumps(r))
'''
r=remote('M40-two-cache-fixed-scope','17',s);(T/'tl-M40-two-cache-fixed-scope-20261203.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
