from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');j='Elder-quota-six-receipt-and-actual-DATA-recovery-20261130-r2';M=B/'readbacks'/j;r={n:json.loads((M/n).read_bytes())for n in ['terminal.json','failure.json','progress.json']if(M/n).is_file()};r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True);print(json.dumps(r))
'''
print(json.dumps(remote('Elder-DATA-recovery-r2-current','11',s))[:2400])
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Matched-Ns-six-algorithm-residuals-analysis4-20261130');r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()};print(json.dumps(r))
'''
print(json.dumps(remote('Ns-residual-analysis4-current','4',s))[:2400])
