from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import pack_controls,remote
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
local=json.loads((T/'tl-v7-final-r1-package-prepared-20261205.json').read_bytes())
job='M40-scientific-docx-v7-final-r1-20261205';B='/media/user/Data/TimeLearnerRefactor';C=B+'/requests/'+job
q=dict(kind='timelearner_algorithm_v7_final_archive_publication_request',schema_version=1,job_id=job,base=B,actor=B+'/operators/matched-physical-485c2ee51047-20261204',actor_commit='485c2ee51047cc7fc4931d96ce7c1eb20835f9a1',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',workspace='/home/user/TimeLearnerSdkBuilds/scientific-docx-v7-final-r1-20261205',cache_relative='report-cache/2026-12-05/algorithm-descriptions-v7-final-r1',catalogue_relative='experiments/2026-12-05/algorithm-descriptions/v7-final-r1.json',archive=local['archive'],source_root=local['source_root'],members=local['members'])
D=T/'tl-v7-final-publication-controls-20261205-r1';assert not D.exists();D.mkdir()
worker=(T/'tl_v7_final_archive_receiver_20261205.py').read_bytes();ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker);q['worker_sha256']=hashlib.sha256(worker).hexdigest();write_json_record(D/'request.json',q,output_root=T)
packet=pack_controls(D,'Declare final v7 scientific DOCX archive publication with no Native execution');packet['control_directory']=C
script='''from pathlib import Path
import json,subprocess,base64,hashlib,ast
p=PAYLOAD;C=Path(p['control_directory']);assert not C.exists();C.mkdir()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
subprocess.run(['git','init','-q',str(C)],check=True,capture_output=True);subprocess.run(['git','-C',str(C),'index-pack','--stdin'],input=raw,check=True,capture_output=True);subprocess.run(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],check=True,capture_output=True)
q=json.loads((C/'request.json').read_bytes());assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];ast.parse((C/'worker.py').read_bytes(),feature_version=(3,10))
print(json.dumps(dict(control_commit=p['commit'],control_directory=str(C),request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),worker_sha256=q['worker_sha256'],Native_started=False)))
'''.replace('PAYLOAD',repr(packet))
installed=remote('v7-final-publication-install-20261205','17',script)
write_json_record(T/'tl-v7-final-publication-installed-20261205.json',installed,output_root=T)
raw=Path(local['archive']['path']).read_bytes();assert len(raw)==local['archive']['bytes']and hashlib.sha256(raw).hexdigest()==local['archive']['sha256']
command=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','python3 -B '+C+'/worker.py '+C+'/request.json']
p=subprocess.run(command,input=raw,capture_output=True,timeout=240)
(T/'tl-v7-final-publication-20261205.stdout').write_bytes(p.stdout);(T/'tl-v7-final-publication-20261205.stderr').write_bytes(p.stderr)
if p.returncode:raise RuntimeError('Publication transport returned '+str(p.returncode)+': '+p.stderr.decode('utf8','replace')[-2000:])
result=json.loads(p.stdout);assert result['publication']['released']and result['publication']['source_root']==local['source_root']and result['publication']['total_pages']==148
write_json_record(T/'tl-v7-final-publication-receipt-20261205.json',result,output_root=T)
print(json.dumps(dict(catalogue=result['catalogue_file'],package=result['publication']['complete_reproduction_package'],documents=len(result['publication']['documents']),released=True,archive_free_after=result['publication']['archive_free_after']),ensure_ascii=False))
