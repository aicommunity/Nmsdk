from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');j='rs-candidate-short-continuous-rotation2-elder11-20261130';C=B/'requests'/j;O=B/'readbacks'/j;assert not O.exists()and not(B/'readbacks'/(j+'-native')).exists();(C/'cancel.request').write_text('Superseded before Native: wait for verified duplicate retirement after the sole worker slot is released.');print(json.dumps(dict(cancel_requested=True,no_native_output=True,unit=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True))))
'''
print(json.dumps(remote('Elder-Rs-rotation2-waiter-cancel-before-Native','11',s)))
