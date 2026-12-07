from pathlib import Path
import datetime, hashlib, html, json, os, shutil, subprocess, sys, threading, time, traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,arc,data=map(Path,[q['base'],q['actor'],q['archive'],q['data']])
O=B/'readbacks'/q['job_id'];S=B/'readbacks'/q['source_job'];SC=B/'requests'/q['source_job']
cache=data/'cache/timelearner'/q['job_id']
sys.path.insert(0,str(A));os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(arc),MPLCONFIGDIR=str(cache/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime

def load(p):return json.loads(p.read_bytes())
def require(v,why):
    if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not O.exists() and not cache.exists(),'fresh_report_required')
require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'canonical_archive_marker_changed')
require(load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3','Data2_marker_changed')
before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic()
while not (S/'terminal.json').is_file():
    require(not (S/'failure.json').exists(),'source_attempt_failed_preserved')
    require(time.monotonic()-begun<q['wait_seconds'] and not (C/'cancel.request').exists(),'source_wait_budget')
    time.sleep(10)
require(load(S/'terminal.json')['execution']=='completed','source_not_completed')
owner=load(S/'owner.json');stat=Path('/proc',str(owner['pid']),'stat')
for _ in range(10):
    if not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']):break
    time.sleep(1)
require(not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'source_controller_live')
roots=[S,SC]
for pid in ['asymrm_c1nf','tau_h0_cquarter']:
    for phase in ['conversion','threshold']:
        key=q['source_job']+'-'+pid+'-'+phase
        roots.extend([B/'requests'/key,B/'readbacks'/(key+'-inputs'),B/'readbacks'/key])
require(all(p.is_dir() for p in roots),'complete_edited_native_sources_required')
groups=[p.parent for root in roots for p in root.glob('**/process/contained/request.json')]
require(len(groups)==10 and all(inspect(p)['all_processes_closed'] for p in groups),'ten_completed_native_groups_required')
require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+6*1024**3,'report_local_disk_admission')
require(shutil.disk_usage(data).free>=32*1024**3+1024**3,'report_Data2_disk_admission')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
resources=coalesce_resource_requests([dict(path=str(p),access=a) for p,a in [(A,'read'),(C,'read'),(arc,'read'),(O,'write')]+[(p,'read') for p in roots]])
lease=pool.reserve(q['job_id'],resources,ttl_seconds=900,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=6*1024**3))
volume_path=B/'resource-reservations-disk2tb.sqlite3'
volume=Reservations.open_existing(volume_path) if volume_path.exists() else Reservations(volume_path,capacity=dict(disk_bytes=8*1024**3),disk_root=data)
volume_lease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=900,demands=dict(disk_bytes=1024**3))
archive_registry=B/'resource-reservations-archive-publication.sqlite3'
archive_pool=Reservations.open_existing(archive_registry) if archive_registry.exists() else Reservations(archive_registry,capacity=dict(disk_bytes=1024**3),disk_root=arc)
archive_lease=archive_pool.reserve(q['job_id']+'-publication',[dict(path=str(arc),access='write')],ttl_seconds=900,demands=dict(disk_bytes=1024**3))
O.mkdir();cache.mkdir()
write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
stop=threading.Event();errors=[];lock=threading.Lock();started=time.monotonic()
def guard():
    require(not errors,'report_watchdog_failed');require(not (C/'cancel.request').exists(),'report_cancelled')
    require(time.monotonic()-started<18000,'report_wall_budget');require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'report32GiB_disk_floor')
    require(shutil.disk_usage(data).free>=32*1024**3,'report_Data2_disk_floor')
    require(_allocated_output_bytes(O)<=6*1024**3 and _allocated_output_bytes(cache)<=1024**3,'report_output_budget')
    require(shutil.disk_usage(arc).free>=8*1024**3,'archive_Data_disk_floor')
    with lock:
        pool.heartbeat(lease['token'],ttl_seconds=900);volume.heartbeat(volume_lease['token'],ttl_seconds=900)
        archive_pool.heartbeat(archive_lease['token'],ttl_seconds=900)
def watch():
    while not stop.wait(10):
        try:guard()
        except BaseException as e:
            errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
t=threading.Thread(target=watch,daemon=True);t.start()
try:
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots();ax.plot([0,1],[0,1]);fig.canvas.draw();plt.close(fig)
    write(O/'plotting-runtime.json',plotting_runtime());write(O/'closures.json',dict(groups=[inspect(p) for p in groups]))
    cases=[]
    for pid in ['asymrm_c1nf','tau_h0_cquarter']:
        for phase in ['baseline','confirmation','frozen-test']:
            root=S/pid/phase
            proof=audit_run_manifest(root/'run-manifest.json');audit=load(root/'run-manifest.json')['analysis']
            write(O/(pid+'-'+phase+'-audit.json'),dict(manifest_proof=proof,analysis=audit))
            case=load(S/pid/(phase+'-result.json'));require(proof['run_evidence_consistent'] and audit['frozen_model_verified'] and audit['metrics']['pooled_counts']==case['counts'],'full_primary_counts_changed')
            cases.append(dict(profile_id=pid,phase=phase,counts=case['counts'],threshold=case['threshold'],model_revision=case['model_revision'],condition_fingerprint=case['condition_fingerprint']))
            guard()
    files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
    for i,root in enumerate(roots+[A]):
        for folder,dirs,names in os.walk(root,followlinks=False):
            dirs[:]=sorted(d for d in dirs if d!='.git')
            require(not any((Path(folder)/d).is_symlink() for d in dirs),'source_directory_alias')
            for name in sorted(names):
                if name=='.git':continue
                p=Path(folder)/name
                if p.is_symlink():require(p.parent.name=='EventsLog' and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'] and p.resolve(strict=True).parent==p.parent,'unexpected_source_alias')
                files['source-'+str(i)+'/'+p.relative_to(root).as_posix()]=p
        if (root/'.git').exists():
            def git(*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT)
            head=git('rev-parse','HEAD').decode().strip()
            for name in git('ls-tree','-r','--name-only',head).decode().splitlines():
                p=root/name
                if p.is_file():require(p.read_bytes()==git('show',head+':'+name),'tracked_controls_changed')
            if root!=A:
                bundle=O/('source-'+str(i)+'-controls.bundle');git('bundle','create',str(bundle),'HEAD');files['controls/'+bundle.name]=bundle
    for root in roots:
        for lp in root.glob('**/process/loaded-files.json'):
            for r in load(lp):
                p=Path(r['path']);actual=file_record(p);require(actual['size']==r['size'] and actual['sha256']==r['sha256'],'loaded_bytes_changed')
                files['actual-loaded-files/'+r['sha256']+'/'+p.name]=p
    for p in O.glob('*.json'):files['audit/'+p.name]=p
    body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);guard()
    catalogue=arc/'experiments/2026-12-01'/(q['job_id']+'.json')
    receipt=dict(kind='timelearner_Branch_Rs_AsymRm_Cpair_actual_recognition_primary',schema_version=1,
        bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],
        source_Train_catalogue=q['source_Train_catalogue'],source_roots=[str(p) for p in roots],python_actor_commit=q['actor_commit'],cases=cases,
        full_primary_audit_passed=True,same_matrix=True,independent_holdout=False,original_training_outcome='budget_exhausted',training_certificate_transferred=False,
        original_groups_reobserved_closed=True,new_model_calls=0,independent_restore_pending=True,scientific_verdict=None)
    cat_record=write(catalogue,receipt,arc)
    require(receipt['bundle']['bytes']+receipt['primary']['bytes']+cat_record['size']<=1024**3,'publication_byte_budget')
    plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[])
    for case in cases:
        pid,phase=case['profile_id'],case['phase'];identity=(pid+'-'+phase).replace('_','-')
        plan['cases'].append(dict(id=identity,scale_group=pid.replace('_','-'),title_mode='pattern',
            context_title='Branch / Rs / '+pid+' / '+phase+' / Same-Matrix; Train budget_exhausted',
            native_directory=str(S/pid/phase/'native'),bundle=file_record(O/'bundle/bundle.json'),primary=receipt['primary'],
            primary_member_prefix='source-0/'+pid+'/'+phase+'/native',source_catalog=dict(relative_path=catalogue.relative_to(arc).as_posix(),bytes=cat_record['size'],sha256=cat_record['sha256'])))
    write(cache/'gallery-plan.json',plan,cache)
    prepared=prepare(cache/'gallery-plan.json',cache/'prepared');require(prepared['observations']==48,'all48_observations_required')
    figures=render(cache/'prepared/sources.json',cache/'figures');require(len(figures['figures'])==48,'all48_soma_figures_required')
    sections=[]
    for case in cases:
        pid,phase=case['profile_id'],case['phase'];identity=(pid+'-'+phase).replace('_','-');destination=cache/identity;destination.mkdir()
        spec,observations=load_physical_model_data_evaluation(S/pid/phase/'native/evaluation.json')
        lt=render_lt_decisions(spec,observations,case['threshold'],destination,include_native_tiles=False,context_label='Branch Rs '+pid+' '+phase+'; actual native LT; Same-Matrix')
        require(lt['all_declared_trials_rendered'] and lt['all_observations_complete'] and not lt['native_observations_changed'],'all_LT_observations_required')
        write(cache/(identity+'-LT.json'),lt,cache)
        views=[]
        for trial in lt['trials']:
            for view in trial['views']:
                image=next(n for n in view['files'] if n.endswith('.png'))
                link=identity+'/'+trial['folder']+'/'+image
                views.append('<figure><div class="canvas"><img loading="lazy" src="'+html.escape(link,quote=True)+'"></div><figcaption>'+html.escape(trial['sample_id']+'; '+view['view'])+'</figcaption></figure>')
        sections.append('<section><h2>'+html.escape(identity+' '+str(case['counts']))+'</h2>'+''.join(views)+'</section>');guard()
    (cache/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Branch Rs C pair</title><style>body{margin:24px;font:16px system-ui}.canvas{overflow-x:auto}img{max-width:none}section{border-top:1px solid #ccd}</style><h1>Branch Rs: C = 1 и 0,25 нФ</h1><p>Все48 полных наблюдений: baseline, подтверждение порога и frozen Test для каждой модели. Train остановлен по бюджету. Same-Matrix не является независимой оценкой. Входы и события спайка зарегистрированы; LT не заменяется максимумом участка сомы. Масштаб рисунков сохраняется, широкие виды прокручиваются.</p><a href="figures/index.html">Потенциал сомы и входные импульсы всех48 реакций</a>'+''.join(sections)+'</html>',encoding='utf8')
    write(cache/'summary.json',dict(cases=cases,primary_catalogue=cat_record,observations=48,new_model_calls=0,visual_review_complete=False),cache)
    require(_source_snapshot(A,q['actor_commit'])==before,'actor_changed');guard()
    write(O/'terminal.json',dict(execution='completed',catalogue=cat_record,receipt=receipt,cache=str(cache),html_viewer=str(cache/'index.html'),observations=48,visual_review_complete=False,new_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
    write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_model_calls=0,original_sources_retained=True));raise
finally:
    stop.set();t.join(15);pool.release(lease['token'],note='Full actual recognition primary audit and report task ended; no Native model calls.')
    if (O/'terminal.json').is_file():
        volume.release(volume_lease['token'],note='All48 derived Soma/LT reactions; unique primary retained in canonical external archive.')
        archive_pool.release(archive_lease['token'],note='Canonical primary publication complete; objects retained.')
