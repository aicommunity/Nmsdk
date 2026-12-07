from pathlib import Path
import json,os,sys,subprocess
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import subprocess,json
B=Path('/home/user/Nmsdk-experiments');J='Jump12-physical-before-history-native10-20261202-r2';U='timelearner-'+J+'.service';q=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',U,'-p','MainPID','-p','InvocationID'],text=True).splitlines());assert q['MainPID']=='420800'and q['InvocationID']=='0eb7abdfad824096981d11adb9969c10'
C=B/'requests'/J;O=B/'readbacks'/J;assert not(O/'snapshot/native-gate').exists()
f=C/'cancel.request';reason='Source review found a mixed auto declaration involving QJsonValueRef; cancel compilation before Native tests. Preserve this SDK; a corrected source gets a fresh attempt.'
with f.open('x',encoding='utf8')as stream:stream.write(reason+'\\n')
print(json.dumps(dict(job_id=J,cancel_requested=True,source_not_modified=True,scientific_experiment_stopped=False,reason=reason)))
'''
r=remote('physical-snapshot-r2-source-review-cancel','12',s,timeout=45);(T/'tl-physical-snapshot-r2-source-review-cancel-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
