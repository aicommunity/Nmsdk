from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');J='Jump12-physical-before-history-native10-20261202';unit='timelearner-'+J+'.service';O=B/'readbacks'/J
s=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','InvocationID'],text=True).splitlines());assert s['MainPID']=='407914'and s['InvocationID']=='cf527a29098042e693e3cafce46ae181'
p=Path('/proc/407914');stat=(p/'stat').read_text().rsplit(') ',1)[1].split();assert stat[19]=='685167739'and not(p/'task/407914/children').read_text().strip()
assert not(O/'reservation.json').exists()and not Path('/home/user/Nmsdk-operators/physical-before-history-20261202').exists()and not Path('/home/user/Nmsdk-builds/'+J).exists()
subprocess.run(['systemctl','--user','stop',unit],check=True,capture_output=True,timeout=30)
after=subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True);assert 'MainPID=0'in after
print(json.dumps(dict(job_id=J,owned_unit_stopped=True,stopped_before_source_materialization=True,new_Native_calls=0,reason='Declared 20 GiB output exceeds actual 16 GiB Main disk capacity; no runtime or experiment changed.',before=s,after=after)))
'''
r=remote('physical-snapshot-prebuild-capacity-stop','12',s,timeout=50);(T/'tl-physical-snapshot-prebuild-capacity-stop-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
