from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import hashlib,json,subprocess,sys
B=Path('/home/user/Nmsdk-experiments');J='classic-ns-tau-cquarter-cadence32-worker4-20261201';C=B/'requests'/J;O=B/'readbacks'/J
def rec(p):return dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
q=json.loads((C/'campaign.json').read_bytes());wrapper=json.loads((C/'request.json').read_bytes());rows=list(O.glob('*-result.json'));result=json.loads((rows[0]).read_bytes());P=Path(result['native_manifest']['path']).parent/'process'
actor=B/'operators/cadence32-archive-7817e37324aa-20261202';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
pool=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect()
rt=json.loads(Path(q['runtime']['path']).read_bytes());first=json.loads((P/'result.json').read_bytes())
print(json.dumps(dict(campaign=q,campaign_file=rec(C/'campaign.json'),owner=rec(O/'owner.json'),source_job=rec(Path(q['source_manifest']['path']).parent/'native/job.json'),actor=dict(path=str(actor),commit=subprocess.check_output(['git','-C',str(actor),'rev-parse','HEAD'],text=True).strip()),pool=dict(capacity=pool['capacity'],reserved=pool['reserved']),first_Native_result={k:v for k,v in first.items()if k not in('runtime','loaded_process_files')},runtime_source=rt['source_closure'],source_unit=wrapper['unit'],source_unit_state=subprocess.run(['systemctl','--user','show',wrapper['unit'],'-p','MainPID','-p','InvocationID'],capture_output=True,text=True).stdout)))
'''
v=remote('Worker4-balanced-preflight-inputs-20261202','4',s)
(T/'tl-Worker4-balanced-preflight-inputs-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(campaign=v['campaign'],owner=v['owner'],source_job=v['source_job'],actor=v['actor'],pool=v['pool'],Native_result_keys=list(v['first_Native_result']),unit=v['source_unit_state']),ensure_ascii=False))
