from pathlib import Path
import sys,os,json,shutil,traceback,subprocess,time
sys.dont_write_bytecode=True;actor=Path('/home/user/Nmsdk-operators/closed-gallery-fr6');commit='73268d4d1c7169e2d8ab62b764e80568d0a0eb03';sys.path.insert(0,str(actor));out=Path('/home/user/Nmsdk-experiments/fourth-full-gallery-fr7');out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.validation import package_fingerprint,fixture_fingerprint
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));write(out/'source-snapshot-before.json',_source_snapshot(actor,commit));assert shutil.disk_usage(out).free>=12*1024**3
 environment=Path('/home/user/Nmsdk-tools/plot-runtime-fr4');assert load(environment/'terminal.json')['execution']=='completed';site=environment/'venv/lib/python3.10/site-packages';assert site.is_dir();inputs=Path('/home/user/Nmsdk-experiments/fourth-gallery-inputs-fr5');sources=load(inputs/'primary-sources.json');restoration=restore_native_bundle(inputs/'bundle.json',out/'Windows8-restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==357;write(out/'Windows8-restoration.json',restoration)
 base=Path('/home/user/Nmsdk-experiments');reference=base/'jump12-fourth-independent-worker4-fq42/restored/reference';jump12=base/'jump12-fourth-independent-worker4-fq42/restored/jump12';worker4=base/'own-fourth-independent-worker4-fq51/restored/worker4';bundles=dict(reference=base/'jump12-fourth-independent-worker4-fq38/packages/reference/bundle.json',windows8=inputs/'bundle.json',jump12=base/'jump12-fourth-independent-worker4-fq38/packages/jump12/bundle.json',worker4=base/'branch-complete-primary-worker4-fq32/packed/bundle.json');cases=[]
 for key,p in bundles.items():
  actual=file_record(p);expected=sources[key]['objects']['bundle.json'];assert actual['sha256']==expected['sha256']and actual['size']==expected['bytes']
 def add(key,role,root,prefix):cases.append(dict(id=role,scale_group='branch-fourth-all16',title_mode='fourth_time',native_directory=str(root/prefix),bundle=file_record(bundles[key]),primary=sources[key]['objects']['primary.tar.xz'],primary_member_prefix=prefix,source_catalog=sources[key]['catalog']))
 for role in ['reference-reset','reference-preserve','t560-reset','t560-preserve']:add('reference',role,reference,role+'/output/native')
 for tick in [640,720]:
  for policy in ['reset','preserve']:
   role='t'+str(tick)+'-'+policy;add('windows8',role,out/'Windows8-restored',role+'/output/native')
 for key,ticks,root in [('jump12',[800,880],jump12),('worker4',[1040,1120],worker4)]:
  for tick in ticks:
   for policy in ['reset','preserve']:
    role='t'+str(tick)+'-'+policy;add(key,role,root,'fourth-history/'+role+'/run/native')
 assert len(cases)==16;fixtures=out/'fixtures';fixtures.mkdir();write(fixtures/'plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));count,digest=fixture_fingerprint(fixtures,'plan.json');module='Scripts.StructTrain.TimeLearner.tests.test_closed_physical_gallery';names=['test_actual_complete_run_keeps_labels_events_and_primary_bindings','test_duplicate_case_ids_are_rejected','test_unknown_schema_is_rejected','test_primary_member_digest_cannot_be_substituted','test_missing_real_observation_cannot_produce_a_gallery'];suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id='closed-physical-gallery-actual-five',package_fingerprint=package_fingerprint(),modules=[module],expected_test_ids=[module+'.ClosedPhysicalGalleryTest.'+n for n in names],fixtures=dict(TIMELEARNER_CLOSED_GALLERY_SOURCE=dict(pattern='plan.json',files=count,fingerprint=digest)));write(out/'suite.json',suite)
 wrapper=out/'worker.py';wrapper.write_text('from pathlib import Path\nimport sys,os,runpy\nsys.dont_write_bytecode=True\nsys.path.insert(0,'+repr(str(site))+')\nsys.path.insert(0,'+repr(str(actor))+')\nos.environ["MPLCONFIGDIR"]='+repr(str(out/'mpl-cache'))+'\nmodule=sys.argv[1];sys.argv=sys.argv[1:];runpy.run_module(module,run_name="__main__")\n')
 runtime=dict(schema_version=2,source_closure=dict(role='closed_complete_physical_gallery_and_actual_data_validation',operator_root=commit),executable=file_record(Path(sys.executable)),app_ini=file_record(fixtures/'plan.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='scientific_figures_no_native_model_execution',worker=file_record(wrapper),renderer=file_record(actor/'Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py'),python_packages=file_record(environment/'requirements.lock.txt')));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 def run(phase,args,seconds):
  def monitor(state):assert shutil.disk_usage(out).free>=10*1024**3,'gallery_disk_guard'
  result=execute(runtime,['-B',str(wrapper),*args],actor,out/(phase+'-process'),seconds,memory_bytes=8*1024**3,tasks=128,cooperative_capture=False,monitor=monitor);write(out/(phase+'-process-result.json'),result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured',phase+'_failed'
 run('validation',['Scripts.StructTrain.TimeLearner.validation',str(out/'suite.json'),'--fixture','TIMELEARNER_CLOSED_GALLERY_SOURCE='+str(fixtures),'--output',str(out/'validation')],1800);checked=load(out/'validation/result.json');assert checked['executed_tests']==5 and checked['assertion_status']=='passed'and not checked['skipped'];write(out/'validation-accepted.json',dict(actual_data_checks=5,skips=0,source_commit=commit,scientific_verdict=None))
 run('prepare',['Scripts.StructTrain.TimeLearner.closed_physical_gallery','--plan',str(fixtures/'plan.json'),'--output',str(out/'report')],1800);prepared=load(out/'report/preparation.json');assert prepared['observations']==128 and len(prepared['cases'])==16
 run('render',['Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials','--sources',str(out/'report/sources.json'),'--output',str(out/'report/figures')],7200);manifest=load(out/'report/figures/manifest.json');assert len(manifest['figures'])==128 and len(list((out/'report/figures').glob('*.png')))==256;write(out/'source-snapshot-after.json',_source_snapshot(actor,commit));assert file_record(fixtures/'plan.json')==runtime['app_ini'];files={}
 for p in out.rglob('*'):
  if p.is_file()and not p.is_symlink()and not p.is_relative_to(out/'Windows8-restored')and not p.is_relative_to(out/'mpl-cache')and p!=out/'worker.log':files[p.relative_to(out).as_posix()]=p
 files['coordinator.py']=Path(__file__)
 for p in site.rglob('*'):
  assert not p.is_symlink()
  if p.is_file():files['plot-environment/site-packages/'+p.relative_to(site).as_posix()]=p
 for p in environment.iterdir():
  if p.is_file():files['plot-environment/metadata/'+p.name]=p
 for phase in ['validation','prepare','render']:
  for rec in load(out/(phase+'-process/loaded-files.json')):
   p=Path(rec['path']);assert file_record(p)==rec;files['actual-renderer-loaded-bytes/'+rec['sha256']]=p
 assert sum(p.stat().st_size for p in files.values())<=6*1024**3;packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);record=dict(kind='timelearner_complete_fourth_protocol_readable_gallery_preparation',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},source_commit=commit,cases=16,trials=128,PNG=256,SVG=256,all_case_observations_reaudited=True,all_primary_members_bound=True,actual_data_validation5_passed=True,complete_plot_environment_preserved=True,all_actual_renderer_loaded_bytes_preserved=True,all_processes_closed=True,visual_review_complete=False,independent_restoration_pending=True,native_experiment_started=False,scientific_verdict=None);write(out/'producer-result.json',record);write(out/'terminal.json',dict(execution='completed',cases=16,trials=128,PNG=256,visual_review_complete=False,independent_restoration_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
