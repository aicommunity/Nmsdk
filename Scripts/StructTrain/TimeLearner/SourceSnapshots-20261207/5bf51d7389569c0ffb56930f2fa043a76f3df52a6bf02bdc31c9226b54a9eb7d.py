import sys,os,json,subprocess,hashlib
from pathlib import Path
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s='''import json,subprocess,sys
from pathlib import Path
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/matched-physical-485c2ee51047-20261204'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
old='Jump12-matched-ClassicRs-legacy-complete-primary-20261204-r1';state=subprocess.check_output(['systemctl','--user','show','tl-'+old+'.service','-p','MainPID'],text=True);assert state.strip()=='MainPID=0'
main=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();arc=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3').inspect();assert not any(v['state']=='held'and v['job_id']==old for v in main['leases']);assert arc['available']['disk_bytes']>=8*1024**2
print(json.dumps(dict(old_parent_closed=True,old_main_lease_held=False,archive_capacity=arc['available'])))
'''
r=remote('ClassicRs-archive-r1-closure-and-r2-admission-20261204','12',s,timeout=45);(T/'tl-ClassicRs-archive-r2-prelaunch-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();path='Scripts/StructTrain/TimeLearner/matched_scientific_primary.py';raw=subprocess.check_output(['git','-C',str(R),'show',head+':'+path]);blob=subprocess.check_output(['git','-C',str(R),'rev-parse',head+':'+path],text=True).strip();assert b'archive_lease=archive_disk.reserve'in raw
old=T/'Jump12-matched-ClassicRs-legacy-complete-primary-20261204-r1-controls';q=json.loads((old/'request.json').read_bytes());job='Jump12-matched-ClassicRs-legacy-complete-primary-20261204-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir();(D/'worker.py').write_bytes(raw)
q.update(job_id=job,unit='tl-'+job,archive_registry='/home/user/Nmsdk-experiments/resource-reservations-archive-publication.sqlite3',worker_sha256=hashlib.sha256(raw).hexdigest(),worker_Git=dict(repository='https://github.com/aicommunity/Nmsdk.git',commit=head,path=path,blob=blob),preserved_prepublication_failure='r1 correctly rejected cross-filesystem catalogue write from home-bound Main pool before primary copying. No Native/Train/Test repeated; r2 reserves catalogue Data4 volume separately and retains32GiB floor on jump host.')
(D/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
r=control_dispatch('12',q['base'],job,D,memory=2*1024**3,wall=7600);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(dict(job=job,dispatch=r)))
