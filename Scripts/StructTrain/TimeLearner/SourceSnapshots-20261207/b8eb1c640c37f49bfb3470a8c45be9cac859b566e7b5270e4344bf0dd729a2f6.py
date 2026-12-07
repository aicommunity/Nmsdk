from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');progress=json.loads((R/'StructuralInhibitionScientificProgress-20261203.json').read_bytes())['scientific_cases']
cases=[]
for case,c in progress.items():
 j=c.get('recognition_job_id','')
 if not j.startswith('Jump12-'):continue
 cases.append(dict(case_id=case,recognition_job=j,source_jobs=[j]+(['Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r1']if case=='Classic-Rs-Gen-both'else[]),source_training_outcome=c['training_outcome'],Test_counts=c['Test_counts'],recognition_model_revision=c['recognition_model_revision']))
assert len(cases)==9
inspection=remote('Jump12-nine-recognition-producer-inputs','12',"""from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');jobs=JOBS;r={}
for j in jobs:
 C=B/'requests'/j;q=json.loads((C/'request.json').read_bytes());r[j]={k:q[k]for k in('actor','actor_commit','runtime','unit')if k in q};r[j]['terminal_exists']=(B/'readbacks'/j/'terminal.json').is_file()
print(json.dumps(r))
""".replace('JOBS',repr([c['recognition_job']for c in cases])))
(T/'tl-Jump12-nine-recognition-producer-inputs-20261203.json').write_text(json.dumps(inspection,indent=2)+'\n','utf8')
for j,v in inspection.items():assert v['terminal_exists']
last=inspection[cases[-1]['recognition_job']];actor=last['actor'];commit=last['actor_commit']
job='Jump12-nine-closed-inhibition-recognition-primaries-20261203-r1';D=T/(job+'-controls');D.mkdir();w=(T/'tl-nine-recognition-primary-worker-20261203.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
q=dict(kind='timelearner_nine_closed_Linux_recognition_primary_publication',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor=actor,actor_commit=commit,data='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',cases=cases,minimum_metadata_free_bytes=32*1024**3,maximum_shared_bytes=6*1024**3,maximum_wall_seconds=14400,worker_sha256=hashlib.sha256(w).hexdigest(),purpose='Publish all exact closed recognition inputs, outputs, process bindings and control Git for nine existing Linux Tests. Preserve all original Train statuses and earlier refusals. No Native repeats.')
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('12',q['base'],job,D,memory=2*1024**3,wall=15000);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,actor=actor,actor_commit=commit,case_ids=[c['case_id']for c in cases])))
