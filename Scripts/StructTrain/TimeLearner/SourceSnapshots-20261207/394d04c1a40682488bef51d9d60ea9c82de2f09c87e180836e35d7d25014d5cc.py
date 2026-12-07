from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
prior=json.loads((T/'tl-ClassicRs-short16-reader-gallery-20261203-dispatch.json').read_bytes())
q=prior['request'];old=q['job_id'];q['job_id']=old+'-r2';q['unit']='timelearner-'+q['job_id'];D=T/(q['job_id']+'-controls');assert not D.exists();D.mkdir();oldD=T/(old+'-controls')
for name in ('controller-module.py','renderer.py','admission-tests.py'):(D/name).write_bytes((oldD/name).read_bytes())
worker=(oldD/'worker.py').read_text('utf8')
bad="sys.argv=[str(C/'controller-module.py'),str(C/'request.json')]\nrunpy.run_path(str(C/'controller-module.py'),init_globals={'__package__':'Scripts.StructTrain.TimeLearner'},run_name='__main__')"
good="import importlib.util\nspec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.declared_cadence_gallery',C/'controller-module.py')\nmodule=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)\nmodule.restoration_policy(q);module.validate_gallery_budget(q)\nmodule.run(C/'request.json')"
assert worker.count(bad)==1;worker=worker.replace(bad,good);ast.parse(worker);(D/'worker.py').write_text(worker,'utf8')
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();q['renderer_source']['path']=q['base']+'/requests/'+q['job_id']+'/renderer.py';q['previous_bootstrap_failure_retained']=old
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('17',q['base'],q['job_id'],D,memory=q['memory_bytes'],wall=q['maximum_wall_seconds'],cpu_quota_percent=200,transport_timeout=55)
(T/'tl-ClassicRs-short16-reader-gallery-20261203-r2-dispatch.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
