from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
proof=json.loads((T/'tl-closed-balanced-long16-current-20261202.json').read_bytes())['short_archive_terminal'];terminal=proof['value'];assert terminal['execution']=='completed'
job='M40-BranchRs-balanced-short16-independent-gallery-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
assets=[('generated_metadata.py','generated_metadata.py'),('external_archive.py','external_archive.py'),('closed_physical_gallery.py','closed_physical_gallery.py'),('plot_algorithm_trials.py','publications/plot_algorithm_trials.py'),('linux_data2_cadence_gallery.py','linux_data2_cadence_gallery.py')]
for name,path in assets:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/name).write_bytes(raw)
worker=r'''from pathlib import Path
import sys,json,hashlib,importlib.util,traceback
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve(strict=True).parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
try:
 for name,digest in q['assets'].items():
  if hashlib.sha256((C/name).read_bytes()).hexdigest()!=digest:raise ValueError('reader_asset_changed:'+name)
 def module(name,path):
  if name in sys.modules:raise ValueError('reader_module_already_imported:'+name)
  spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.generated_metadata',C/'generated_metadata.py')
 module('Scripts.StructTrain.TimeLearner.external_archive',C/'external_archive.py')
 module('Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials',C/'plot_algorithm_trials.py')
 module('Scripts.StructTrain.TimeLearner.closed_physical_gallery',C/'closed_physical_gallery.py')
 reader=module('Scripts.StructTrain.TimeLearner.linux_data2_cadence_gallery',C/'linux_data2_cadence_gallery.py')
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.external_archive import resolve
 named=Path(q['archive_root'])/q['catalogue_relative_path'];r=file_record(named)
 if r['sha256']!=q['catalogue']['sha256']or r['size']!=q['catalogue']['bytes']:raise ValueError('reader_named_catalogue_bytes_changed')
 catalogue=json.loads(resolve(q['catalogue'],Path(q['archive_root'])).read_bytes())
 if len(reader.catalogue_cases(catalogue))!=16:raise ValueError('reader_expected_sixteen_balanced_conditions')
 reader.run(C/'request.json')
except BaseException as e:
 p=C/'startup-or-operation-failure.json'
 if not p.exists():p.write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0),indent=2)+'\n','utf8')
 raise
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_Data2_closed_orders_independent_gallery',schema_version=1,job_id=job,unit='timelearner-'+job,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/report-cache-timing-4188fa7749db-20261201',actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',catalogue=terminal['catalogue'],catalogue_relative_path=terminal['catalogue_relative_path'],memory_bytes=4*1024**3,maximum_local_bytes=32*1024**2,maximum_cache_bytes=16*1024**3,maximum_gallery_bytes=4*1024**3,plotting_site='/media/user/Data/TimeLearnerRefactor/plot-venv-a1/lib/python3.12/site-packages',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),new_Native_calls=0,original_Train_not_promoted=True)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(control_dispatch('17',q['base'],job,D,memory=q['memory_bytes'],wall=21600),ensure_ascii=False))
