from pathlib import Path
import ast, hashlib, json, os, shutil, sys
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='M40-ClassicRs-long16-local-SomaLT-gallery-20261202';D=T/(job+'-controls')
assert not D.exists();D.mkdir()
source=T/'M40-ClassicNs-cadence32-local-SomaLT-gallery-20261202-r3-controls'
q=json.loads((source/'request.json').read_bytes())
evidence=json.loads((R/'Docs/StructTrain/TimeLearner/ClassicRsLong16IndependentReader-20261202.json').read_bytes())
assert evidence['complete_conditions']==16 and evidence['complete_observations']==128
assert evidence['terminal']['value']['execution']=='completed'
q.update(kind='timelearner_Data2_closed_orders_independent_gallery',job_id=job,unit='timelearner-'+job,
 catalogue=evidence['terminal']['value']['source_catalogue'],
 catalogue_relative_path='experiments/2026-12-02/M40-ClassicRs-balanced-long16-primary-Data2-20261202-r3.json')
for name in ('worker.py','gallery-module.py'):shutil.copyfile(source/name,D/name)
assert hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
assert hashlib.sha256((D/'gallery-module.py').read_bytes()).hexdigest()==q['gallery_module_sha256']
for name in ('worker.py','gallery-module.py'):ast.parse((D/name).read_text('utf8'),feature_version=(3,10))
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('17',q['base'],job,D,memory=q['memory_bytes'],wall=27000,transport_timeout=55)
(T/'tl-M40-Rs-long16-gallery-dispatch-20261202.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,new_Native_calls=0,expected_conditions=16,expected_observations=128)))
