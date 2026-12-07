from pathlib import Path
import datetime,hashlib,html,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,arc,data=map(Path,[q['base'],q['actor'],q['archive'],q['data']]);O=B/'readbacks'/q['job_id'];cache=data/'cache/timelearner'/q['job_id'];P=O/'report'
sys.path.insert(0,str(A));os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(arc),MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
def load(p):return json.loads(p.read_bytes())
def require(v,why):
    if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not O.exists() and not cache.exists(),'fresh_reader_required')
require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'canonical_marker_changed')
require(load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3','Data2_marker_changed')
cats={}
for role in ['Train','recognition']:
    rec=q['catalogues'][role];p=Path(rec['path']);require(file_record(p)==rec,'canonical_catalogue_changed:'+role);cats[role]=load(p)
require(cats['Train']['members']==2535 and cats['recognition']['members']==1470 and len(cats['recognition']['cases'])==6,'exact_primary_inventory_required')
require(cats['recognition']['full_primary_audit_passed'] and cats['recognition']['original_training_outcome']=='budget_exhausted','source_primary_audit_required')
before=_source_snapshot(A,q['actor_commit']);require(shutil.disk_usage(B).free>=36*1024**3,'reader_local_disk_admission')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(O,'write')]],ttl_seconds=900,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=4*1024**3))
volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
volume_lease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=900,demands=dict(disk_bytes=1024**3))
archive_pool=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
archive_lease=archive_pool.reserve(q['job_id']+'-receipt',[dict(path=str(arc),access='write')],ttl_seconds=900,demands=dict(disk_bytes=64*1024**2))
O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
def guard():
    require(not errors and time.monotonic()-started<18000 and not (C/'cancel.request').exists(),'reader_watchdog')
    require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3,'reader32GiB_disk_or_output_budget')
    require(shutil.disk_usage(data).free>=32*1024**3 and (not cache.exists()or _allocated_output_bytes(cache)<=1024**3),'cache_disk_or_output_budget')
    with lock:
        pool.heartbeat(lease['token'],ttl_seconds=900);volume.heartbeat(volume_lease['token'],ttl_seconds=900);archive_pool.heartbeat(archive_lease['token'],ttl_seconds=900)
def watch():
    while not stop.wait(10):
        try:guard()
        except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
t=threading.Thread(target=watch,daemon=True);t.start()
try:
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots();ax.plot([0,1],[0,1]);fig.canvas.draw();plt.close(fig);write(O/'plotting-runtime.json',plotting_runtime())
    restored={};proofs={}
    for role,cat in cats.items():
        (O/'progress.json').write_text(json.dumps(dict(phase='independent-archive-restoration',archive=role))+'\n')
        packet=O/(role+'-packet');packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary'])
        target=O/(role+'-restored');proofs[role]=restore_native_bundle(packet/'bundle.json',target,compatibility=RETAIN_ALIASES)
        write(O/(role+'-restoration.json'),proofs[role]);restored[role]=target;guard()
    training=[]
    for pid in ['asymrm_c1nf','tau_h0_cquarter']:
        (O/'progress.json').write_text(json.dumps(dict(phase='full-restored-training-audit',profile_id=pid))+'\n')
        root=restored['Train']/'source-0'/pid/'train/native';job=load(root/'job.json');audit=audit_execution('train',root,job)
        require(audit['training_outcome']=='budget_exhausted' and audit['completed_boundary']is False,'original_Train_status_changed')
        write(O/(pid+'-Train-audit.json'),audit);ex=load(root/'execution.json');training.append(dict(profile_id=pid,outcome=audit['training_outcome'],completed_boundary=False,native_execution_counts=ex['native_execution_counts'],model_revision=ex['model_revision']));guard()
    plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[])
    rec_cat=q['catalogues']['recognition']
    for case in cats['recognition']['cases']:
        pid,phase=case['profile_id'],case['phase'];identity=(pid+'-'+phase).replace('_','-')
        plan['cases'].append(dict(id=identity,scale_group=pid.replace('_','-'),title_mode='pattern',context_title='Branch / Rs / '+pid+' / '+phase+' / Same-Matrix; Train budget_exhausted',native_directory=str(restored['recognition']/'source-0'/pid/phase/'native'),bundle=file_record(O/'recognition-packet/bundle.json'),primary=cats['recognition']['primary'],primary_member_prefix='source-0/'+pid+'/'+phase+'/native',source_catalog=dict(relative_path=Path(rec_cat['path']).relative_to(arc).as_posix(),bytes=rec_cat['size'],sha256=rec_cat['sha256'])))
    write(O/'gallery-plan.json',plan);(O/'progress.json').write_text(json.dumps(dict(phase='local-48-Soma-LT-render'))+'\n')
    P.mkdir();prepared=prepare(O/'gallery-plan.json',P/'prepared');require(prepared['observations']==48,'all48_observations_required')
    figures=render(P/'prepared/sources.json',P/'figures');require(len(figures['figures'])==48,'all48_soma_figures_required')
    sections=[]
    for case in cats['recognition']['cases']:
        pid,phase=case['profile_id'],case['phase'];identity=(pid+'-'+phase).replace('_','-');destination=P/identity;destination.mkdir()
        spec,observations=load_physical_model_data_evaluation(restored['recognition']/'source-0'/pid/phase/'native/evaluation.json')
        lt=render_lt_decisions(spec,observations,case['threshold'],destination,include_native_tiles=False,context_label='Branch Rs '+pid+' '+phase+'; actual native LT; Same-Matrix')
        require(lt['all_declared_trials_rendered'] and lt['all_observations_complete'] and not lt['native_observations_changed'],'all_LT_observations_required');write(P/(identity+'-LT.json'),lt)
        views=[]
        for trial in lt['trials']:
            for view in trial['views']:
                image=next(n for n in view['files']if n.endswith('.png'));link=identity+'/'+trial['folder']+'/'+image
                views.append('<figure><div class="canvas"><img loading="lazy" src="'+html.escape(link,quote=True)+'"></div><figcaption>'+html.escape(trial['sample_id']+'; '+view['view'])+'</figcaption></figure>')
        sections.append('<section><h2>'+html.escape(identity+' '+str(case['counts']))+'</h2>'+''.join(views)+'</section>');guard()
    (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Branch Rs C pair</title><style>body{margin:24px;font:16px system-ui}.canvas{overflow-x:auto}img{max-width:none}section{border-top:1px solid #ccd}</style><h1>Branch Rs: C = 1 и 0,25 нФ</h1><p>Все48 полных наблюдений: baseline, подтверждение порога и frozen Test. Train budget_exhausted. Same-Matrix, без независимой holdout выборки. Входы и спайки зарегистрированы, LT не заменяется максимумом участка сомы. Масштаб сохраняется; широкие виды прокручиваются.</p><a href="figures/index.html">Сома и входы всех48 реакций</a>'+''.join(sections)+'</html>',encoding='utf8')
    write(P/'summary.json',dict(cases=cats['recognition']['cases'],source_catalogues=q['catalogues'],observations=48,new_model_calls=0,visual_review_complete=False))
    require(not cache.exists(),'new_cache_required');shutil.copytree(P,cache)
    sources={p.relative_to(P).as_posix():file_record(p)for p in P.rglob('*')if p.is_file()};previous=None;stable=None;settling=[]
    for attempt in range(6):
        guard()
        try:
            actual={name:file_record(cache/name)for name in sources}
            require(set(actual)=={p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()},'cache_file_set_changed')
            require(all(actual[n]['size']==r['size'] and actual[n]['sha256']==r['sha256']for n,r in sources.items()),'cache_copy_bytes_changed')
            if previous==actual:stable=actual;break
            previous=actual
        except RuntimeError as e:
            require(str(e).startswith('file changed during provenance capture: '+str(cache)),'cache_nonsettling_error:'+repr(e))
            settling.append(dict(attempt=attempt,reason=repr(e)));previous=None
        time.sleep(2)
    require(stable is not None,'cache_two_complete_stable_readbacks_required');write(O/'cache-files.json',dict(files=stable));write(O/'cache-readback.json',dict(files=len(stable),bytes=sum(r['size']for r in stable.values()),two_complete_stable_readbacks=True,settling=settling))
    require(_source_snapshot(A,q['actor_commit'])==before,'actor_changed');require(all(file_record(Path(r['path']))==r for r in q['catalogues'].values()),'source_catalogues_changed');guard()
    evidence={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
    for p in O.glob('*.json'):evidence['reader/'+p.name]=p
    body=create_native_bundle(evidence,O/'reader-bundle',dictionary_bytes=8*1024**2,deduplicate_content=True)
    receipt=dict(kind='timelearner_Branch_Rs_AsymRm_Cpair_independent_primary_and_48_gallery',schema_version=1,source_catalogues=q['catalogues'],restored_members=dict(Train=2535,recognition=1470),training=training,cases=cats['recognition']['cases'],all48_observations_audited_and_rendered=True,bundle=store(O/'reader-bundle/bundle.json',arc),primary=store(O/'reader-bundle/primary.tar.xz',arc),members=len(evidence),cache=str(cache),cache_files=len(stable),two_complete_stable_cache_readbacks=True,visual_review_complete=False,original_process_ownership_reattested=False,new_model_calls=0,scientific_verdict=None)
    cat=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc)
    write(O/'terminal.json',dict(execution='completed',catalogue=cat,receipt=receipt,html_viewer=str(cache/'index.html'),new_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
    write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),original_sources_retained=True,new_model_calls=0));raise
finally:
    stop.set();t.join(15);pool.release(lease['token'],note='Independent archive reader and local renderer ended; no Native model calls.')
    if (O/'terminal.json').is_file():
        volume.release(volume_lease['token'],note='Complete cache copied with two full stable readbacks.');archive_pool.release(archive_lease['token'],note='Independent reader receipt published.')
