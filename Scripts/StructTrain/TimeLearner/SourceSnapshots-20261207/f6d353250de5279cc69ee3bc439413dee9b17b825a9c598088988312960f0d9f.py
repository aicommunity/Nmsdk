from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
e=json.loads((T/'tl-cycle-Jump12-Branch32-Data2-archive-current-20261201-20261130.json').read_bytes());assert e['rc']==0;producer=json.loads(e['stdout']);terminal=producer['files']['terminal.json'];assert terminal['execution']=='completed'
j='M40-BranchRs-cadence32-Data2-independent-gallery-20261201-r3';D=T/(j+'-controls');assert not D.exists();D.mkdir()
assets=[('external_archive.py','external_archive.py'),('closed_physical_gallery.py','closed_physical_gallery.py'),('plot_algorithm_trials.py','publications/plot_algorithm_trials.py'),('linux_data2_cadence_gallery.py','linux_data2_cadence_gallery.py')]
for name,path in assets:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/name).write_bytes(raw)
worker=r'''from pathlib import Path
import sys,json,hashlib,importlib.util,traceback
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.external_archive',C/'external_archive.py')
 module('Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials',C/'plot_algorithm_trials.py')
 module('Scripts.StructTrain.TimeLearner.closed_physical_gallery',C/'closed_physical_gallery.py')
 gallery=sys.modules['Scripts.StructTrain.TimeLearner.closed_physical_gallery']
 prior_plan=Path(q['reused_restoration']['cache']).parent/'M40-BranchRs-cadence32-Data2-independent-gallery-20261201-r2/gallery-plan.json'
 plan=json.loads(prior_plan.read_bytes())
 for row in plan['cases']:row['source_catalog']['relative_path']=q['catalogue_relative_path']
 assert len(gallery.validate_plan(plan))==32
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 named=Path(q['archive_root'])/q['catalogue_relative_path'];named_record=file_record(named)
 assert named_record['sha256']==q['catalogue']['sha256']and named_record['size']==q['catalogue']['bytes']
 m=module('Scripts.StructTrain.TimeLearner.linux_data2_cadence_gallery',C/'linux_data2_cadence_gallery.py');m.run(C/'request.json')
except BaseException as e:
 p=C/'startup-or-operation-failure.json'
 if not p.exists():p.write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0),indent=2)+'\n')
 raise
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf-8')
q=dict(kind='timelearner_Data2_closed32_independent_gallery',schema_version=1,job_id=j,unit='timelearner-'+j,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/report-cache-timing-4188fa7749db-20261201',actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',catalogue=terminal['catalogue'],catalogue_relative_path=terminal['catalogue']['object'],memory_bytes=4*1024**3,maximum_local_bytes=32*1024**2,maximum_cache_bytes=16*1024**3,maximum_gallery_bytes=4*1024**3,plotting_site='/media/user/Data/TimeLearnerRefactor/plot-venv-a1/lib/python3.12/site-packages',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),uses_immutable_catalogue_object_not_reserialized_named_index=True)
reused=json.loads(json.loads((T/'tl-cycle-M40-restoration-reuse-records-20261201-20261130.json').read_bytes())['stdout'])
index=json.loads(json.loads((T/'tl-cycle-M40-Branch32-named-index-proof-r2-20261201-20261130.json').read_bytes())['stdout'])['files']['terminal.json']
q.update(schema_version=2,reused_restoration={k:reused[k]for k in ['cache','proof','request']},original_reader_failure=reused['failure'],catalogue_relative_path=index['catalogue_relative_path'],exact_named_catalogue=index['exact_named_catalogue'])
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('17',q['base'],j,D,memory=q['memory_bytes'],wall=21600),ensure_ascii=False))
