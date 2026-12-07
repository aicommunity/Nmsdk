from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
pre=json.loads((T/'tl-ClassicRs-short16-archive-render-admission-20261203.json').read_bytes())
expansion=json.loads((T/'tl-ClassicRs-short16-expansion-and-renderer-20261203.json').read_bytes())
job='m40-classicrs-short16-reader-gallery-20261203';D=T/(job+'-controls');assert not D.exists();D.mkdir()
B='/media/user/Data/TimeLearnerRefactor';C=B+'/requests/'+job
module=(R/'Scripts/StructTrain/TimeLearner/linux_data2_cadence_gallery.py').read_bytes()
renderer=(R/'Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py').read_bytes()
tests=(R/'Scripts/StructTrain/TimeLearner/tests/test_gallery_split_volume_limits.py').read_bytes()
worker=r'''from pathlib import Path
import os,sys,json,hashlib,ast,runpy,unittest,io
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A))
for name,key in [('worker.py','worker_sha256'),('controller-module.py','controller_sha256'),('renderer.py','renderer_sha256'),('admission-tests.py','admission_tests_sha256')]:
 raw=(C/name).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=q[key]:raise ValueError('controlled_gallery_source_changed:'+name)
 ast.parse(raw)
os.environ['TIMELEARNER_GALLERY_WORKER']=str(C/'controller-module.py')
space=runpy.run_path(str(C/'admission-tests.py'),run_name='controlled_gallery_tests')
suite=unittest.defaultTestLoader.loadTestsFromTestCase(space['GallerySplitVolumeLimits']);stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
(C/'admission-tests.log').write_text(stream.getvalue(),'utf8')
record=dict(testsRun=result.testsRun,skipped=len(result.skipped),failures=len(result.failures),errors=len(result.errors),new_Native_calls=0)
(C/'admission-tests.json').write_text(json.dumps(record,indent=2)+'\n','utf8')
if result.testsRun!=7 or result.skipped or not result.wasSuccessful():raise ValueError('gallery_budget_tests_failed')
sys.argv=[str(C/'controller-module.py'),str(C/'request.json')]
runpy.run_path(str(C/'controller-module.py'),init_globals={'__package__':'Scripts.StructTrain.TimeLearner'},run_name='__main__')
'''
for name,raw in [('worker.py',worker.encode()),('controller-module.py',module),('renderer.py',renderer),('admission-tests.py',tests)]:
 ast.parse(raw);(D/name).write_bytes(raw)
assert expansion['expanded_bytes']+4*1024**3<=12*1024**3
assert pre['free']['/media/user/Data']>=8*1024**3+8*1024**2
assert pre['free']['/home/user']>=32*1024**3+12*1024**3
assert pre['main_pool']['reserved']['slots']==0 and pre['home_pool']['reserved']['disk_bytes']==0
q=dict(kind='timelearner_Data2_closed_orders_independent_gallery',schema_version=4,base=B,actor=B+'/operators/split-output-archive-55405cc0632a-20261202-r2',actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',job_id=job,unit='timelearner-'+job,output_root='/home/user/TimeLearnerCadenceOutputs',output_registry='resource-reservations-cadence-os.sqlite3',controller_disk_bytes=8*1024**2,minimum_controller_free_bytes=8*1024**3,maximum_output_bytes=12*1024**3,minimum_output_free_bytes=32*1024**3,memory_bytes=4*1024**3,maximum_local_bytes=8*1024**2,maximum_cache_bytes=12*1024**3,maximum_gallery_bytes=4*1024**3,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',maximum_wall_seconds=21600,restoration_compatibility='retain-regular-glog-aliases-v1',catalogue=pre['catalogue_ref'],catalogue_relative_path=pre['terminal.json']['catalogue_relative_path'],plotting_site=expansion['plotting_site'],source_root_commit=None,new_Native_calls=0)
q.update(worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),controller_sha256=hashlib.sha256(module).hexdigest(),renderer_sha256=hashlib.sha256(renderer).hexdigest(),admission_tests_sha256=hashlib.sha256(tests).hexdigest(),renderer_source=dict(path=C+'/renderer.py',size=len(renderer),sha256=hashlib.sha256(renderer).hexdigest()))
(T/'tl-ClassicRs-short16-reader-gallery-prepared-20261203.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
declaration=dict(kind='timelearner_Classic_Rs_short16_independent_reader_gallery_declaration',schema_version=1,job_id=job,source_archive=pre['terminal.json'],expected_conditions=16,expected_complete_observations=128,expected_rows=expansion['rows'],expanded_primary_bytes=expansion['expanded_bytes'],logical_members=expansion['members'],source_model_revision=pre['catalogue_document']['model_revision'],original_training_outcome=pre['catalogue_document']['source_training_outcome'],new_Native_calls=0,new_Train=False,source_controller_module='Scripts/StructTrain/TimeLearner/linux_data2_cadence_gallery.py',controller_sha256=q['controller_sha256'],limits={k:q[k]for k in ('memory_bytes','controller_disk_bytes','minimum_controller_free_bytes','maximum_output_bytes','minimum_output_free_bytes','maximum_gallery_bytes','maximum_wall_seconds')},acceptance=['restore all1037 logical primary files; no omitted historic regular glog aliases','rescore exactly16 declared conditions/128 observations and actual event timing','verify identical frozen model and threshold, not only pooled counts','render all128 Soma and128 LT figures with actual inputs and spike events','review selected scientific images and publish complete reproducible report cache'],state='prepared_not_launched')
(R/'Docs/StructTrain/TimeLearner/ClassicRsShort16ReaderGallery-20261203.json').write_text(json.dumps(declaration,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'job_id':job,'logical_members':expansion['members'],'expanded_bytes':expansion['expanded_bytes'],'new_Native_calls':0,'state':'prepared_not_launched'}))
