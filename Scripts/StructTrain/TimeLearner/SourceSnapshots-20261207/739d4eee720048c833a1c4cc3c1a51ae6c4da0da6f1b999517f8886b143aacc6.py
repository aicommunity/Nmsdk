from pathlib import Path
import gc,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR=map(Path,[q[k]for k in('base','actor','archive_root')]);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
    req(not errors and time.monotonic()-started<4800 and not(C/'cancel.request').exists(),'CNs_pair_cancel_or_wall')
    req(shutil.disk_usage(B).free>=24*1024**3 and _allocated_output_bytes(O)<=5*1024**3,'CNs_pair_local_floor_or_bound')
    req(shutil.disk_usage(AR).free>=8*1024**3,'CNs_pair_archive_floor')
    if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
    if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'CNs_pair_worker_changed');before=_source_snapshot(A,q['actor_commit'])
    req(shutil.disk_usage(B).free>=29*1024**3 and shutil.disk_usage(AR).free>=8*1024**3+32*1024**2,'CNs_pair_initial_disk_admission')
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
    resources=[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write'),(AR,'read')]]
    resources.extend(dict(path=r['directory'],access='read')for r in q.get('retained_restorations',{}).values())
    for previous in q.get('prior_attempts',[]):
        resources.extend(dict(path=str(B/role/previous['job_id']),access='read')for role in('requests','readbacks'))
    lease=pool.reserve(q['job_id'],coalesce_resource_requests(resources),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=5*1024**3))
    dl=disk.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=32*1024**2))
    write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    def watch():
        while not stop.wait(10):
            try:guard()
            except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
    thread=threading.Thread(target=watch,daemon=True);thread.start();guard();cases=[];earlier_files={}
    for previous in q.get('prior_attempts',[]):
        for path,expected in previous['records'].items():
            p=Path(path);r=file_record(p);req(dict(size=r['size'],sha256=r['sha256'])==expected,'CNs_pair_previous_receipt_changed:'+path)
            earlier_files['earlier/'+previous['job_id']+'/'+('control/'if p.parent.name==previous['job_id']and p.parent.parent.name=='requests'else'reader/')+p.name]=p
        pc=B/'requests'/previous['job_id'];req(subprocess.check_output(['git','-C',str(pc),'rev-parse','HEAD'],text=True).strip()==previous['control_commit'],'CNs_pair_previous_control_commit_changed')
        bp=O/(previous['job_id']+'.bundle');subprocess.run(['git','-C',str(pc),'bundle','create',str(bp),'--all'],check=True,capture_output=True);earlier_files['earlier/'+previous['job_id']+'/control.bundle']=bp
    for source in q['sources']:
        host=source['host'];topology=source['topology'];write('progress-'+host+'-restore.json',dict(phase='restore_original_Train_Test',host=host,topology=topology))
        path=AR/source['catalogue_relative_path'];req(file_record(path)['sha256']==source['catalogue_sha256'],'CNs_pair_source_catalogue_changed')
        cat=json.loads(path.read_bytes());req(cat['members']==source['members'],'CNs_pair_wrong_original_scope')
        packet=O/('packet-'+host);packet.mkdir();shutil.copyfile(resolve(cat['bundle'],AR),packet/'bundle.json');shutil.copyfile(resolve(cat['primary'],AR),packet/'primary.tar.xz')
        bundle=json.loads((packet/'bundle.json').read_bytes());identities={(v['bytes'],v['sha256'])for v in bundle['members'].values()}
        retained=q.get('retained_restorations',{}).get(host)
        if retained:
            restored=Path(retained['directory']);req(restored.is_dir()and not restored.is_symlink(),'CNs_pair_retained_directory_missing')
            actual={p.relative_to(restored).as_posix():p for p in restored.rglob('*')if p.is_file()or p.is_symlink()}
            req(set(actual)==set(bundle['members']),'CNs_pair_retained_member_set_changed')
            for i,(name,p)in enumerate(actual.items()):
                req(not p.is_symlink()and p.resolve().is_relative_to(restored.resolve()),'CNs_pair_retained_link_or_escape')
                rec=file_record(p);req(dict(bytes=rec['size'],sha256=rec['sha256'])==bundle['members'][name],'CNs_pair_retained_member_changed:'+name)
                if i%128==0:guard()
            restoration=dict(archive_members_verified=len(actual),source_bundle=file_record(packet/'bundle.json'),target=str(restored),full_exact_member_size_SHA256_readback=True,reused_after_closed_reader_failure=retained['prior_job'],original_archive_again_verified_by_resolve=True)
        else:
            restored=O/('restored-'+host);restoration=restore_native_bundle(packet/'bundle.json',restored,compatibility=RETAIN_ALIASES)
        req(restoration['archive_members_verified']==source['members'],'CNs_pair_missing_original_member');write('restoration-'+host+'.json',restoration);guard()
        N=restored/'source-1/train/native';job=json.loads((N/'job.json').read_bytes());write('progress-'+host+'-train-audit.json',dict(phase='production_Train_audit',host=host,topology=topology))
        credit=q.get('completed_audit_credit',{}).get(host);prior_reader=Path(credit['reader_directory'])if credit else None
        train=json.loads((prior_reader/('Train-audit-'+host+'.json')).read_bytes())if prior_reader else audit_execution('train',N,job)
        req(train['training_outcome']=='budget_exhausted'and not train['completed_boundary'],'CNs_pair_original_Train_status_changed')
        write('Train-audit-'+host+'.json',train);execution=json.loads((N/'execution.json').read_bytes())
        exrec=dict(model_revision=execution['model_revision'],native_execution_counts=execution['native_execution_counts'])
        req(exrec['native_execution_counts']==dict(native_trials=372,sampled_frames=1339572),'CNs_pair_original_Train_probe_scope_changed')
        loaded_counts=[]
        for lp in [restored/'source-1/train/process/loaded-files.json']+[restored/('source-20/'+p+'/process/loaded-files.json')for p in('baseline','confirmation','frozen-test')]:
            records=json.loads(lp.read_bytes());req(all((r['size'],r['sha256'])in identities for r in records),'CNs_pair_original_loaded_bytes_missing:'+str(lp));loaded_counts.append(dict(member=lp.relative_to(restored).as_posix(),records=len(records)))
        del train,job,execution;gc.collect();guard();phases=[]
        for phase in('baseline','confirmation','frozen-test'):
            write('progress-'+host+'-'+phase+'-audit.json',dict(phase='production_evaluation_audit',host=host,evaluation_phase=phase))
            E=restored/('source-20/'+phase+'/native');j=json.loads((E/'job.json').read_bytes())
            if prior_reader:
                audit=json.loads((prior_reader/(host+'-'+phase+'-audit.json')).read_bytes());timing=json.loads((prior_reader/(host+'-'+phase+'-timing.json')).read_bytes());trial_ids=[v['trial_id']for v in audit['metrics']['trials']]
            else:
                audit=audit_execution('physical-model-evaluate',E,j,(j['source_model_data'],));spec,observations=load_physical_model_data_evaluation(E/'evaluation.json');timing=summarize_trial_timing(spec,observations,audit['metrics']);trial_ids=[o['trial_id']for o in observations];del spec,observations
            physical=audit_physical_model_data(j['source_model_data'],frozen=True);counts={k:audit['metrics']['pooled_counts'][k]for k in('TP','FP','FN','TN')}
            expected=dict(TP=0,FP=0,FN=1,TN=7)if phase=='baseline'else dict(TP=1,FP=6,FN=0,TN=1)
            req(counts==expected and audit['metrics']['validity']=='valid'and len(trial_ids)==8 and audit['frozen_model_verified'],'CNs_pair_original_evaluation_changed')
            req(physical['effective_threshold']==(100 if phase=='baseline'else 0.015805019498043027),'CNs_pair_original_threshold_changed')
            write(host+'-'+phase+'-audit.json',audit);write(host+'-'+phase+'-timing.json',timing)
            phases.append(dict(phase=phase,counts=counts,model_revision=physical['model_revision'],threshold=physical['effective_threshold'],timing=timing,trial_ids=trial_ids))
            del audit,physical;gc.collect();guard()
        fp=AR/source['figure_catalogue_relative_path'];req(file_record(fp)['sha256']==source['figure_catalogue_sha256'],'CNs_pair_figure_catalogue_changed')
        fc=json.loads(fp.read_bytes());req(fc['members']==152,'CNs_pair_figure_scope_changed');fpacket=O/('figure-packet-'+host);fpacket.mkdir()
        shutil.copyfile(resolve(fc['bundle'],AR),fpacket/'bundle.json');shutil.copyfile(resolve(fc['primary'],AR),fpacket/'primary.tar.xz')
        fr=O/('figures-restored-'+host);frestore=restore_native_bundle(fpacket/'bundle.json',fr,compatibility=RETAIN_ALIASES);req(frestore['archive_members_verified']==152,'CNs_pair_figure_member_missing')
        write('figure-restoration-'+host+'.json',frestore)
        fm=json.loads((fr/'report/figures/manifest.json').read_bytes());lt=json.loads((fr/'report/LT-report.json').read_bytes());write('figure-manifest-'+host+'.json',fm);write('LT-report-'+host+'.json',lt)
        cases.append(dict(topology=topology,amplitude_control='Ns',C_search='On',source_catalogue=file_record(path),original_members=source['members'],restoration=restoration,original_Train=exrec,training_outcome='budget_exhausted',completed_boundary=False,loaded_byte_bindings=loaded_counts,phases=phases,observations=24,figure_catalogue=file_record(fp),figure_members_verified=152,figures_restored=str(fr),selected_visual_QA_pending=True,completed_audit_credit=credit,source_process_ownership_not_reattested=True))
        write('cases-so-far-'+host+'.json',dict(cases=cases));guard()
    req(_source_snapshot(A,q['actor_commit'])==before,'CNs_pair_actor_changed')
    report=dict(kind='timelearner_original_CNs_On_pair_independent_full_Train_and24_reader',schema_version=1,cases=cases,original_members_verified=sum(c['original_members']for c in cases),original_figures_verified=304,complete_observations=48,all_original_Train_and_Test_audited=True,source_outcomes_preserved=True,selected_visual_QA_pending=True,original_process_ownership_not_reattested=True,new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write('report.json',report);files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py',**earlier_files}
    current_bundle=O/'current-control.bundle';subprocess.run(['git','-C',str(C),'bundle','create',str(current_bundle),'--all'],check=True,capture_output=True);files['producer/control.bundle']=current_bundle
    for p in O.glob('*.json'):files['reader/'+p.name]=p
    body=create_native_bundle(files,O/'reader-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(O/'reader-primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
    catalogue=dict(report,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'])
    write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);named=AR/q['output_catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,catalogue,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'CNs_pair_named_catalogue_changed')
    write('terminal.json',dict(execution='completed',validity='independent_all_original_Train_Test_members_and48_observations',catalogue=ref,named_catalogue=file_record(named),selected_visual_QA_pending=True,source_process_ownership_not_reattested=True,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
    stop.set()
    if thread:thread.join(timeout=12)
    if dl:disk.release(dl['token'],note='Original CNs pair independent archive reader receipt publication ended.')
    if lease:pool.release(lease['token'],note='Original CNs pair restoration/Train/Test audit ended without Native call.')
