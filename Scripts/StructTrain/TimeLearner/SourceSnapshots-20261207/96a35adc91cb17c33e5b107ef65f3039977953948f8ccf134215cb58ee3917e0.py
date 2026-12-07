from pathlib import Path
import html,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR=map(Path,[q[k]for k in('base','actor','archive_root')]);O=B/'readbacks'/q['job_id'];P=O/'report';cache=AR/'cache/timelearner'/q['job_id']
assert not O.exists()and not cache.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
sys.path.insert(0,str(A));sys.path.insert(0,q['matplotlib_site'])
os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(AR),MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def req(v,r):
    if not v:raise ValueError(r)
def write(path,v,root=None):return write_json_record(path,v,output_root=O if root is None else root)
def guard():
    req(not errors and time.monotonic()-started<3600 and not(C/'cancel.request').exists(),'Asym24_reader_cancel_or_wall')
    req(shutil.disk_usage(B).free>=24*1024**3 and _allocated_output_bytes(O)<=1024**3,'Asym24_reader_local_floor_or_bound')
    req(shutil.disk_usage(AR).free>=8*1024**3 and(not cache.exists()or _allocated_output_bytes(cache)<=192*1024**2),'Asym24_reader_archive_floor_or_bound')
    if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
    if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Asym24_reader_controls_changed');before=_source_snapshot(A,q['actor_commit'])
    req(shutil.disk_usage(AR).free>=8*1024**3+256*1024**2,'Asym24_reader_archive_admission')
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
    lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write'),(AR,'read')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=1024**3))
    dl=disk.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=256*1024**2))
    write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    def watch():
        while not stop.wait(10):
            try:guard()
            except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
    thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots();ax.plot([0,1],[0,1]);fig.canvas.draw();plt.close(fig);write(O/'plotting-runtime.json',plotting_runtime())
    catpath=AR/q['catalogue_relative_path'];rec=file_record(catpath);req(rec['sha256']==q['catalogue_sha256'],'Asym24_reader_source_catalogue_changed')
    cat=json.loads(catpath.read_bytes());req(cat['members']==235 and len(cat['cases'])==3 and cat['original_Train_outcome']=='invalid_observation','Asym24_reader_source_scope')
    packet=O/'packet';packet.mkdir();shutil.copyfile(resolve(cat['bundle'],AR),packet/'bundle.json');shutil.copyfile(resolve(cat['primary'],AR),packet/'primary.tar.xz')
    restored=O/'restored';restoration=restore_native_bundle(packet/'bundle.json',restored,compatibility=RETAIN_ALIASES)
    req(restoration['archive_members_verified']==235,'Asym24_reader_missing_primary_member');write(O/'restoration.json',restoration)
    plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[]);cases=[]
    for case in cat['cases']:
        phase=case['phase'];N=restored/case['primary_member_prefix'];job=json.loads((N/'job.json').read_bytes());audit=audit_execution('physical-model-evaluate',N,job,(job['source_model_data'],));physical=audit_physical_model_data(job['source_model_data'],frozen=True)
        spec,observations=load_physical_model_data_evaluation(N/'evaluation.json');timing=summarize_trial_timing(spec,observations,audit['metrics'])
        req(audit['frozen_model_verified']and audit['metrics']['validity']=='valid'and len(audit['metrics']['trials'])==8,'Asym24_reader_invalid_observations')
        req(audit['metrics']['pooled_counts']==case['counts']and physical['model_revision']==case['model_revision']and physical['effective_threshold']==case['threshold']and timing==case['timing'],'Asym24_reader_actual_result_changed')
        write(O/(phase+'-audit.json'),audit);write(O/(phase+'-timing.json'),timing);cases.append(dict(phase=phase,counts=case['counts'],model_revision=case['model_revision'],threshold=case['threshold'],timing=timing))
        identity='classic-rs-asym-'+phase;context='Classic / Rs / AsymRm C=1nF / '+phase+' / Same-Matrix; Train invalid_observation'
        plan['cases'].append(dict(id=identity,scale_group='classic-rs-asym-c1nf',title_mode='pattern',context_title=context,native_directory=str(N),bundle=file_record(packet/'bundle.json'),primary=cat['primary'],primary_member_prefix=case['primary_member_prefix'],source_catalog=dict(relative_path=q['catalogue_relative_path'],bytes=rec['size'],sha256=rec['sha256'])))
        guard()
    write(O/'gallery-plan.json',plan);P.mkdir();prepared=prepare(O/'gallery-plan.json',P/'prepared');req(prepared['observations']==24,'Asym24_reader_all24_required')
    figures=render(P/'prepared/sources.json',P/'figures');req(len(figures['figures'])==24,'Asym24_reader_all24_Soma_required')
    lt_manifests=[];sections=[]
    for case in cat['cases']:
        phase=case['phase'];identity='classic-rs-asym-'+phase;dest=P/identity;dest.mkdir()
        spec,observations=load_physical_model_data_evaluation(restored/case['primary_member_prefix']/'evaluation.json')
        lt=render_lt_decisions(spec,observations,case['threshold'],dest,include_native_tiles=False,context_label='Classic Rs AsymRm C=1nF '+phase+'; actual LT; Same-Matrix')
        req(lt['all_declared_trials_rendered']and lt['all_observations_complete']and not lt['native_observations_changed'],'Asym24_reader_all24_LT_required');write(P/(identity+'-LT.json'),lt);lt_manifests.append(dict(phase=phase,manifest=identity+'-LT.json'))
        views=[]
        for trial in lt['trials']:
            for view in trial['views']:
                png=next(n for n in view['files']if n.endswith('.png'));href=identity+'/'+trial['folder']+'/'+png
                views.append('<figure><div style="overflow-x:auto"><img style="max-width:none" loading="lazy" src="'+html.escape(href,quote=True)+'"></div><figcaption>'+html.escape(trial['sample_id']+'; '+view['view'])+'</figcaption></figure>')
        sections.append('<section><h2>'+html.escape(phase+' '+str(case['counts']))+'</h2>'+''.join(views)+'</section>');guard()
    (P/'index.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Classic Rs AsymRm complete24</title><style>body{font:16px system-ui;margin:24px}figure{margin:16px 0}section{border-top:1px solid #ccd}</style><h1>Classic / Rs / AsymRm C=1nF</h1><p>All24 baseline/confirmation/frozen Test observations. Actual input, Soma and LT decision signals. Historical Same-Matrix; Train invalid_observation, no convergence certificate. Full scale is retained; wide views scroll.</p><a href="figures/index.html">All24 Soma reactions and inputs</a>'+''.join(sections)+'</html>',encoding='utf8')
    write(P/'summary.json',dict(cases=cases,observations=24,Soma_trials=24,LT_trials=24,original_Train_outcome='invalid_observation',new_Native_calls=0,visual_review_complete=False))
    local={p.relative_to(P).as_posix():file_record(p)for p in P.rglob('*')if p.is_file()};size=sum(v['size']for v in local.values());req(size<=192*1024**2,'Asym24_reader_cache_byte_bound')
    shutil.copytree(P,cache);previous=None;stable=None;settling=[]
    for attempt in range(6):
        guard()
        try:
            actual={n:file_record(cache/n)for n in local}
            req(set(actual)=={p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()},'Asym24_reader_cache_members_changed')
            req(all(actual[n]['size']==v['size']and actual[n]['sha256']==v['sha256']for n,v in local.items()),'Asym24_reader_cache_copy_changed')
            if previous==actual:stable=actual;break
            previous=actual
        except RuntimeError as e:
            req(str(e).startswith('file changed during provenance capture: '+str(cache)),'Asym24_reader_nonsettling_copy_failure:'+repr(e));settling.append(dict(attempt=attempt,reason=repr(e)));previous=None
        time.sleep(2)
    req(stable is not None,'Asym24_reader_two_stable_readbacks_required');write(O/'cache-files.json',dict(files=stable));write(O/'cache-readback.json',dict(files=len(stable),bytes=size,two_complete_stable_readbacks=True,settling=settling))
    report=dict(kind='timelearner_Classic_Rs_AsymRm_independent24_and_Soma_LT_gallery',schema_version=1,source_catalogue=rec,source_primary=cat['primary'],restoration=restoration,cases=cases,observations=24,Soma_trials=24,LT_trials=24,cache=str(cache),cache_files=len(stable),cache_bytes=size,two_complete_stable_cache_readbacks=True,LT_manifests=lt_manifests,original_Train_outcome='invalid_observation',training_certificate_transferred=False,original_process_ownership_not_reattested_on_other_host=True,visual_review_complete=False,new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write(O/'report.json',report);req(_source_snapshot(A,q['actor_commit'])==before,'Asym24_reader_actor_changed');guard()
    evidence={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
    for p in O.glob('*.json'):evidence['reader/'+p.name]=p
    body=create_native_bundle(evidence,O/'reader-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(O/'reader-primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
    catalogue=dict(report,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'])
    write(O/'catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);named=AR/q['output_catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,catalogue,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'Asym24_reader_named_bytes_differ')
    write(O/'terminal.json',dict(execution='completed',validity='independent24_and_readable_all_pattern_Soma_LT_gallery',catalogue=ref,named_catalogue=file_record(named),verified_primary_members=235,observations=24,Soma_trials=24,LT_trials=24,cache=str(cache),cache_files=len(stable),cache_bytes=size,visual_review_complete=False,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Train=False));raise
finally:
    stop.set()
    if thread:thread.join(timeout=12)
    if dl:disk.release(dl['token'],note='Independent24 gallery archive/cache operation ended; retained source untouched.')
    if lease:pool.release(lease['token'],note='Independent24 restore/metrics/render ended without Native model call.')
