from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=T/'M40-BranchRs-balanced-short16-independent-gallery-20261202-controls';job='M40-BranchRs-balanced-short16-independent-gallery-20261202-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir()
assets=[('generated_metadata.py','generated_metadata.py'),('external_archive.py','external_archive.py'),('portable_primary.py','portable_primary.py'),('closed_physical_gallery.py','closed_physical_gallery.py'),('plot_algorithm_trials.py','publications/plot_algorithm_trials.py'),('linux_data2_cadence_gallery.py','linux_data2_cadence_gallery.py'),('test_data2_cadence_catalogue.py','tests/test_data2_cadence_catalogue.py'),('test_portable_primary.py','tests/test_portable_primary.py')]
for name,path in assets:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/name).write_bytes(raw)
worker=r'''from pathlib import Path
import sys,os,json,hashlib,importlib.util,traceback,unittest,tempfile
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve(strict=True).parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
try:
 for name,digest in q['assets'].items():
  if hashlib.sha256((C/name).read_bytes()).hexdigest()!=digest:raise ValueError('reader_asset_changed:'+name)
 def module(name,path):
  if name in sys.modules:raise ValueError('reader_module_already_imported:'+name)
  spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.generated_metadata',C/'generated_metadata.py')
 module('Scripts.StructTrain.TimeLearner.external_archive',C/'external_archive.py')
 portable=module('Scripts.StructTrain.TimeLearner.portable_primary',C/'portable_primary.py')
 module('Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials',C/'plot_algorithm_trials.py')
 module('Scripts.StructTrain.TimeLearner.closed_physical_gallery',C/'closed_physical_gallery.py')
 reader=module('Scripts.StructTrain.TimeLearner.linux_data2_cadence_gallery',C/'linux_data2_cadence_gallery.py')
 tests=module('Scripts.StructTrain.TimeLearner.tests.test_data2_cadence_catalogue',C/'test_data2_cadence_catalogue.py')
 aliases=module('Scripts.StructTrain.TimeLearner.tests.test_portable_primary',C/'test_portable_primary.py')
 suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(tests),unittest.defaultTestLoader.loadTestsFromTestCase(aliases.RetainRegularAliasesTest)])
 temporary=C/'preflight-tmp';temporary.mkdir();tempfile.tempdir=str(temporary)
 with(C/'preflight-tests.log').open('x',encoding='utf-8',buffering=1)as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 receipt=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),log=file_record(C/'preflight-tests.log'),new_Native_calls=0,tested_reader_sha256=q['assets']['linux_data2_cadence_gallery.py'],tested_portable_primary_sha256=q['assets']['portable_primary.py'])
 (C/'preflight-tests.json').write_text(json.dumps(receipt,indent=2)+'\n','utf8')
 if not result.wasSuccessful()or result.testsRun!=12 or result.skipped:raise ValueError('reader_twelve_regressions_not_all_passed')
 from Scripts.StructTrain.TimeLearner.external_archive import resolve
 named=Path(q['archive_root'])/q['catalogue_relative_path'];r=file_record(named)
 if r['sha256']!=q['catalogue']['sha256']or r['size']!=q['catalogue']['bytes']:raise ValueError('reader_named_catalogue_bytes_changed')
 catalogue=json.loads(resolve(q['catalogue'],Path(q['archive_root'])).read_bytes())
 if len(reader.catalogue_cases(catalogue))!=16 or reader.restoration_policy(q)!=portable.RETAIN_ALIASES:raise ValueError('reader_exact_sixteen_conditions_and_retention_required')
 # Preserve and bind the original refusal; it is not relabelled as a success.
 previous=Path(q['original_reader_failure_path']);old=file_record(previous)
 if 'bundle_alias_owner_missing'not in previous.read_text():raise ValueError('reader_original_refusal_changed')
 (C/'original-refusal.json').write_text(json.dumps(dict(original_failure=old,source_archive_unchanged=True,original_failed_cache_retained=True,new_Native_calls=0),indent=2)+'\n','utf8')
 reader.run(C/'request.json')
except BaseException as e:
 p=C/'startup-or-operation-failure.json'
 if not p.exists():p.write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0),indent=2)+'\n','utf8')
 raise
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,unit='timelearner-'+job,schema_version=3,restoration_compatibility='retain-regular-glog-aliases-v1',original_reader_failure_path='/media/user/Data/TimeLearnerRefactor/readbacks/M40-BranchRs-balanced-short16-independent-gallery-20261202/failure.json',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(control_dispatch('17',q['base'],job,D,memory=q['memory_bytes'],wall=21600),ensure_ascii=False))
