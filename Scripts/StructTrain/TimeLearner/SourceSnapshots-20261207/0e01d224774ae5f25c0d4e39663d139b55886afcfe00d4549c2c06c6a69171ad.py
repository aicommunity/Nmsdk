from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
base=json.loads((T/'Worker4-migration467-primary-multiple-source-controls-20261205-r1-controls/request.json').read_bytes())
jobs=[('missing-parent','acceptance_archive_reused_packet_path',[base['reused_control_directories'][0]]),('unused-parent','acceptance_archive_unused_reused_control',base['reused_control_directories']+['/home/user/Nmsdk-experiments/requests/Worker4-migration467-production-cli-20261205-r1'])]
worker='''from pathlib import Path
import os,sys,json
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
os.execv(sys.executable,[sys.executable,'-B',str(Path(q['actor'])/'Scripts/StructTrain/TimeLearner/acceptance_primary.py'),str(C/'request.json')])
'''
ast.parse(worker,feature_version=(3,10))
out=[]
for name,reason,parents in jobs:
 job='Worker4-migration467-primary-negative-'+name+'-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir();(C/'worker.py').write_bytes(worker.encode())
 q=dict(base,job_id=job,unit='tl-'+job,prepare_actor=False,reused_control_directories=parents,worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),expected_rejection=reason,purpose='Negative archive admission only: explicit reused Git packet parent list '+name+'. Must reject before resource lease/archive object publication; no source mutation/tests/model execution.')
 (C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
 v=control_dispatch('4',q['base'],job,C,memory=512*1024**2,wall=300);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');out.append(v)
print(json.dumps(out))
