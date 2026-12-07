from pathlib import Path,PurePosixPath
import os,sys,json,subprocess,hashlib,ctypes,msvcrt,shutil,time,traceback,threading,datetime,gc,html
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,O,arc,V=map(Path,[q[k]for k in ['base','actor','output','archive','data']]);sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(arc),MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime

def load(p):return json.loads(p.read_bytes())
def require(value,reason):
 if not value:raise RuntimeError(reason)
def write(p,value,root=None):return write_json_record(p,value,output_root=(C if p.is_relative_to(C)else O)if root is None else root)['file']
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
lock=None;stop=threading.Event();errors=[];started=time.monotonic();reader_terminal=None
def guard():
 require(not errors and time.monotonic()-started<q['maximum_wall_seconds'] and not(C/'cancel.request').exists(),'reader_wall_cancel_or_watchdog')
 require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'local_disk_floor')
 if O.exists():require(live_output_bytes(O)<=q['maximum_output_bytes'],'reader_output_bound')
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not O.exists(),'new_owned_exact_control_required')
 require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'bounded_reader_admission')
 api,k=_kernel();old=B/'controls'/q['supersedes_unstarted_reader'];failure=file_record(old/'failure.json');require(failure['sha256']==q['prior_failure_sha256'] and not live(api,k,load(old/'owner.json')),'old_reader_must_be_closed_and_preserved');whole=api.create_job(None,'Local\\TimeLearner-independent-ClassicRs-88-20261201-r2');api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8|0x2000;limits.basic.processes=64;limits.job_memory=q['memory_bytes'];api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));lock=(B/'locks/worker.lock').open('a+b');lock.seek(0)
 if(B/'locks/worker.lock').stat().st_size==0:lock.write(b'0');lock.flush();lock.seek(0)
 msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1);handle=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(handle)))
 finally:k.CloseHandle(handle)
 O.mkdir(parents=True);before=_source_snapshot(A,q['actor_commit']);require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'canonical_marker_changed');require(load(V/'data.root.json')['storage_id']==q['data_storage_id'],'cache_storage_changed');require(shutil.disk_usage(arc).free>=8*1024**3+64*1024**2 and shutil.disk_usage(V).free>=32*1024**3+q['maximum_cache_bytes'],'shared_disk_admission')
 import matplotlib
 matplotlib.use('Agg')
 from matplotlib import pyplot as plt
 probe=plt.figure(figsize=(2,1));probe.add_subplot().plot([0,1],[0,1]);probe.savefig(O/'agg-preflight.png');plt.close(probe);write(O/'preflight.json',dict(plotting_runtime=plotting_runtime(),actor_commit=q['actor_commit'],archive_marker_verified=True,Data2_verified=True,lock='existing-worker.lock',Windows_Job_memory_bytes=q['memory_bytes'],no_new_capacity_registry=True,Native_calls=0));thread=threading.Thread(target=watch,daemon=True);thread.start();write(O/'progress-restore.json',dict(phase='restore-1553-primary-members'))
 p=arc/q['catalogue_relative'];record=file_record(p);require(record['sha256']==q['catalogue_sha256'],'source_catalogue_changed');cat=load(p);require(cat['observations']==88 and len(cat['cases'])==11 and cat['members']==1553 and cat['expanded_bytes']==4157443520,'source_88_inventory_changed');closed=B/'readbacks'/q['reuse_closed_reader'];packet=closed/'packet';R=closed/'restored';restoration=load(closed/'restoration.json');require(restoration['archive_members_verified']==1553 and restoration['compatibility']==RETAIN_ALIASES,'previous_complete_restore_required');bundle_record=file_record(packet/'bundle.json');require(bundle_record['sha256']==cat['bundle']['sha256'] and bundle_record['size']==cat['bundle']['bytes'],'reused_bundle_changed');resolve(cat['bundle'],arc);resolve(cat['primary'],arc);members=load(packet/'bundle.json')['members'];frozen_members={}
 for name,expected in members.items():
  source=R/name;require(source.is_file()and not source.is_symlink()and not source.is_junction(),'reused_primary_alias_or_missing');actual=file_record(source);require(actual['size']==expected['bytes']and actual['sha256']==expected['sha256'],'reused_primary_bytes_changed');frozen_members[name]=actual
 require({f.relative_to(R).as_posix()for f in R.rglob('*')if f.is_file()}==set(members),'reused_primary_namespace_changed');write(O/'restoration.json',restoration);write(O/'reuse-primary-verification.json',dict(previous_reader=q['reuse_closed_reader'],existing_restoration=restoration,all_1553_members_rehashed=True,expanded_bytes_verified=sum(r['size']for r in frozen_members.values()),new_expansion_or_copy=False));guard()
 producer=load(R/'producer/request.json');G=O/'verified-control-Git';G.mkdir();git(G,'init','-q');controls=[]
 for bundle in sorted((R/'controls').glob('source-*-controls.bundle')):
  index=int(bundle.name.split('-')[1]);git(G,'bundle','verify',str(bundle));git(G,'fetch','--no-recurse-submodules','--quiet',str(bundle),'HEAD');head=git(G,'rev-parse','FETCH_HEAD').decode().strip();require(head in producer['source_control_commits'].values(),'unrecognized_control_commit');git(G,'update-ref','refs/heads/source-'+str(index),head);tracked=git(G,'ls-tree','-r','--name-only',head).decode().splitlines();source=R/('source-'+str(index))
  for name in tracked:require((source/name).read_bytes()==git(G,'show',head+':'+name),'control_Git_bytes_changed')
  controls.append(dict(source_index=index,commit=head,tracked_bytes_verified=len(tracked)))
 require(len(controls)==3,'all_three_scientific_controls_required');write(O/'control-Git-verification.json',dict(controls=controls));cases=[];bundle_record=file_record(packet/'bundle.json');loaded_verified=0
 for index,row in enumerate(cat['cases']):
  N=(R/('source-'+str(index))/'run/native').resolve(strict=True);require(N.is_dir(),'primary_native_case_missing');case_id=('continuous'if row['group']=='continuous'else'reset')+'-rotation'+str(row['rotation']);title='Classic · Rs · '+('сохранение динамики'if row['group']=='continuous'else'сброс перед каждым паттерном')+' · цель в позиции '+str(row['target_position']+1)
  cases.append(dict(id=case_id,scale_group='classic-rs-candidate',title_mode='pattern',context_title=title,native_directory=str(N),bundle=bundle_record,primary=cat['primary'],primary_member_prefix='source-'+str(index)+'/run/native',source_catalog=dict(relative_path=q['catalogue_relative'],bytes=record['size'],sha256=record['sha256'])))
  for rec in load(N.parent/'process/loaded-files.json'):
   actual=file_record(R/'actual-loaded-files'/rec['sha256']/PurePosixPath(rec['path']).name);require(actual['size']==rec['size']and actual['sha256']==rec['sha256'],'actual_loaded_bytes_changed');loaded_verified+=1
 write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));write(O/'progress-audit.json',dict(phase='production-native-full-window-audit',cases=11,observations=88));prepared=prepare(O/'gallery-plan.json',O/'prepared');require(prepared['observations']==88 and len(prepared['cases'])==11,'full_88_preparation_required');summaries=[]
 for row,case,proof in zip(cat['cases'],cases,prepared['cases']):
  N=Path(case['native_directory']);spec,obs=load_physical_model_data_evaluation(N/'evaluation.json');audit=load(O/'prepared/audits'/(case['id']+'.json'));metrics=audit['metrics'];require(len(obs)==8 and metrics['pooled_counts']==row['counts'] and all(metrics['pooled_counts'][k]==v for k,v in dict(TP=1,FP=1,FN=0,TN=6).items()) and proof['model_revision']==cat['model_revision'] and metrics['effective_threshold']==cat['threshold'],'native_scoring_or_model_changed');target=next(o for o in obs if o['label']=='target');offsets=[s-target['stimulus_times'][-1]for s in target['spike_times']];require(obs.index(target)==row['target_position'] and offsets==row['target_spike_offsets_seconds'] and obs[-1]['end']-obs[-1]['stimulus_times'][-1]>=2-1e-12,'target_timing_or_tail_changed')
  summaries.append(dict(id=case['id'],group=row['group'],rotation=row['rotation'],target_position=row['target_position'],counts=metrics['pooled_counts'],target_spike_offsets_seconds=offsets,model_revision=cat['model_revision'],threshold=cat['threshold'],observations=8));del spec,obs,audit,metrics,target;gc.collect();guard()
 report=dict(kind='timelearner_Classic_Rs_88_independent_primary_reader',schema_version=1,source_catalogue=record,restoration=restoration,control_Git=controls,actual_loaded_file_records_verified=loaded_verified,cases=summaries,observations_reaudited=88,production_audit_complete=True,original_native_kernel_ownership_reattested=False,new_Native_calls=0,threshold_selected=False,manual_visual_QA_pending=True,scientific_verdict=None);write(O/'reader-report.json',report);require(_source_snapshot(A,q['actor_commit'])==before and file_record(p)==record,'reader_source_changed')
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for name in ['reader-report.json','restoration.json','reuse-primary-verification.json','control-Git-verification.json','preflight.json']:files['reader/'+name]=O/name
 for f in(O/'prepared/audits').glob('*.json'):files['audits/'+f.name]=f
 body=create_native_bundle(files,O/'reader-bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'reader-bundle/bundle.json',arc),primary=store(O/'reader-bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=record,observations_reaudited=88,control_Git_sets_verified=3,original_native_kernel_ownership_reattested=False,temporal_figures_and_manual_QA_pending=True,new_Native_calls=0,scientific_verdict=None);catalogue=write(arc/'experiments/2026-12-01'/(q['job_id']+'-reader.json'),receipt,arc);reader_terminal=dict(execution='completed',catalogue=catalogue,observations_reaudited=88,new_Native_calls=0);write(O/'reader-terminal.json',reader_terminal);guard()
 write(O/'progress-render.json',dict(phase='Soma-and-LT-temporal-figures',observations=88));rendered=render(O/'prepared/sources.json',O/'figures');require(len(rendered['figures'])==88,'all_Soma_views_required');sections=[]
 for case in cases:
  N=Path(case['native_directory']);spec,obs=load_physical_model_data_evaluation(N/'evaluation.json');dest=O/('LT-'+case['id']);dest.mkdir();lt=render_lt_decisions(spec,obs,cat['threshold'],dest,include_native_tiles=False,context_label=case['context_title']);require(lt['all_declared_trials_rendered'] and lt['all_observations_complete'] and not lt['native_observations_changed'],'LT_coverage_changed');write(O/('LT-'+case['id']+'.json'),lt)
  for row in lt['trials']:
   view=next(v for v in row['views']if v['view']=='overview');png=next(n for n in view['files']if n.endswith('.png'));sections.append('<section><h2>'+html.escape(case['context_title']+' · '+row['sample_id'])+'</h2><div class="canvas"><img loading="lazy" src="'+dest.name+'/'+row['folder']+'/'+png+'"></div></section>')
  del spec,obs,lt;gc.collect();guard()
 (O/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Classic/Rs: 88 наблюдений</title><style>body{font:16px system-ui;margin:24px}.canvas{overflow-x:auto}img{width:1920px;max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic/Rs: порядок предъявления и сброс динамики</h1><p>Одна сохранённая модель и фиксированный порог. Во всех 11 случаях получены 1 TP, 1 FP и 6 TN. Ни модель, ни порог здесь не подбирались. Показаны полные окна, фактические входные импульсы и выходные события. Потенциал низкопороговой зоны не означает наличие дополнительной LT-мембраны. Независимое восстановление и повторный анализ завершены; ручная визуальная проверка этих рисунков ещё ожидается.</p><p><a href="figures/index.html">Потенциалы сомы: все 88 реакций и увеличения</a></p>'+''.join(sections),'utf8')
 cache=V/'cache/timelearner'/q['job_id'];require(not cache.exists(),'new_derived_cache_required');cache.mkdir(parents=True);cache_files={};prefixes=['figures','prepared/audits']+['LT-'+c['id']for c in cases]
 for root in [O/name for name in prefixes]:
  for f in root.rglob('*'):
   if f.is_file():cache_files[f.relative_to(O).as_posix()]=f
 for name in ['index.html','reader-report.json','gallery-plan.json']:cache_files[name]=O/name
 for f in O.glob('LT-*.json'):cache_files[f.name]=f
 require(sum(f.stat().st_size for f in cache_files.values())<=q['maximum_cache_bytes'],'derived_cache_size_bound');inventory={}
 for name,f in sorted(cache_files.items()):
  rec=file_record(f);target=cache/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,target);inventory[name]=dict(bytes=rec['size'],sha256=rec['sha256'])
 for attempt in range(2):
  for name,rec in inventory.items():
   actual=file_record(cache/name);require(actual['size']==rec['bytes']and actual['sha256']==rec['sha256'],'cache_bytes_differ')
  time.sleep(2);guard()
 require(_source_snapshot(A,q['actor_commit'])==before and file_record(p)==record,'final_source_changed');summary=dict(kind='timelearner_Classic_Rs_88_temporal_derived_cache',schema_version=1,source_catalogue=record,independent_reader=catalogue,cache_storage_id=q['data_storage_id'],cache_relative='cache/timelearner/'+q['job_id'],cache_inventory=inventory,Soma_trials=88,LT_trials=88,cache_full_read_passes=2,manual_visual_QA_pending=True,publication_ready=False,new_Native_calls=0,scientific_verdict=None);cr=write(cache/'cache.json',summary,V);write(O/'terminal.json',dict(execution='completed',independent_reader=reader_terminal,cache=cr,local_viewer=str(O/'index.html'),shared_viewer=str(cache/'index.html'),Soma_trials=88,LT_trials=88,manual_visual_QA_pending=True,new_Native_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()));write(C/'terminal.json',load(O/'terminal.json'))
except BaseException as e:
 write(C/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),reader_terminal=reader_terminal,watchdog_errors=errors,all_sources_retained=True,no_Native_retry=True));raise
finally:
 stop.set()
 if'thread'in globals():thread.join(15)
 if lock:
  try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
  finally:lock.close()
