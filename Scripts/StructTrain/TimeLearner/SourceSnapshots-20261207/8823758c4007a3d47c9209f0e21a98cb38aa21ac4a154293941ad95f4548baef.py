from pathlib import Path
import copy,gc,hashlib,json,os,shutil,signal,sys,tempfile,threading,time,traceback,unittest
sys.dont_write_bytecode=True

def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
    if not v:raise ValueError(why)
def write(p,v):
    with Path(p).open('x',encoding='utf8',newline='\n')as f:
        json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())

def main(request):
    request=Path(request).resolve(strict=True);C=request.parent;q=load(request);B=Path(q['base']);A=Path(q['actor'])
    require(q['kind']=='timelearner_platform_baseline_closed_postprocess_recovery'and q['schema_version']==4 and
        B==Path('/media/user/Data/TimeLearnerRefactor')and C==B/'requests'/q['job_id'],'refresh_owned_scope')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json,source_closure,loaded_process_files
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.parallel_output_budget import ParallelOutputBudget
    from Scripts.StructTrain.TimeLearner.native_gate import _environment
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,audit_run_manifest
    from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
    from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
    require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'refresh_worker_changed')
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    require((group/'memory.max').read_text().strip()==str(q['controller_memory_bytes'])and
        (group/'memory.swap.max').read_text().strip()=='0','refresh_controller_kernel_limit')
    outputs=ParallelOutputBudget(q,B);M=outputs.meta;P=outputs.output
    require(not M.exists()and not P.exists(),'refresh_fresh_outputs');M.mkdir()
    log=(M/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
    write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;finished=threading.Event();errors=[];watcher=None
    native=Path(q['completed_baseline'])/'process/contained';started=time.monotonic();lock=threading.Lock()
    def closed():return not(native/'request.json').is_file()or inspect(native)['all_processes_closed']
    def guard(_=None):
        with lock:
            require(not errors,'refresh_watchdog_failed:'+repr(errors));require(not(C/'cancel.request').exists(),'refresh_cancelled')
            require(time.monotonic()-started<q['maximum_wall_seconds'],'refresh_wall_limit');outputs.guard()
            if lease is not None:pool.heartbeat(lease['token'],ttl_seconds=1200)
            outputs.heartbeat()
    def watch():
        while not finished.wait(5):
            try:guard()
            except BaseException as e:
                errors.append(repr(e));write(M/'watchdog-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()))
                os.kill(os.getpid(),signal.SIGTERM);return
    try:
        actor_before=_source_snapshot(A,q['actor_commit'])
        for key in ['old_runtime','source_job','source_model','source_manifest']:
            require(file_record(Path(q[key]['path']))==q[key],'refresh_input_changed:'+key)
        outputs.admit();memory=q['controller_memory_bytes']+q['native_memory_bytes']
        available=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
        require(available>=memory+3*1024**3,'refresh_memory_admission')
        demand=dict(slots=1,memory_bytes=memory,disk_bytes=outputs.meta_limit)
        resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),
            (Path(q['old_runtime']['path']).parent,'read'),(Path(q['source_job']['path']).parent,'read'),
            (Path(q['source_model']['path']).parent,'read'),(Path(q['sdk_source']),'read'),(M,'write')]])
        lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=demand);outputs.reserve_volume();P.mkdir()
        write(M/'reservation.json',dict(host=lease,output_volume=outputs.lease));watcher=threading.Thread(target=watch,daemon=True);watcher.start()
        require(audit_run_manifest(Path(q['source_manifest']['path']))['run_evidence_consistent'],'refresh_source_evidence_invalid')

        require(closed(),'refresh_original_native_still_live')
        require(file_record(Path(q['completed_manifest']['path']))==q['completed_manifest']and file_record(Path(q['new_runtime']['path']))==q['new_runtime']and file_record(Path(q['original_failure']['path']))==q['original_failure'],'refresh_completed_inputs_changed')
        failure=load(q['original_failure']['path']);require("trial-0.csv"in failure['traceback']and failure['reason'].startswith('FileNotFoundError'),'refresh_original_postprocessing_failure_changed')
        current=load(q['new_runtime']['path']);verify_runtime(current);shutil.copyfile(q['new_runtime']['path'],M/'runtime.json')
        original=load(q['completed_manifest']['path']);require(audit_run_manifest(Path(q['completed_manifest']['path']))['run_evidence_consistent'],'refresh_completed_baseline_manifest_invalid')
        require(original['execution']=='completed'and original['validity']=='valid'and original['analysis']['frozen_model_verified']and original['runtime_fingerprint']==current['runtime_fingerprint'],'refresh_completed_baseline_not_valid')
        metrics=original['analysis']['metrics'];require(metrics['model_revision']==q['model_revision']and metrics['effective_threshold']==q['threshold'],'refresh_completed_model_or_threshold_changed')
        from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
        newnative=Path(q['completed_baseline'])/'native';oldnative=Path(q['source_job']['path']).parent
        spec,observations=load_physical_model_data_evaluation(newnative/'evaluation.json');require(len(observations)==8,'refresh_exact_eight_observations_required')
        matches=[]
        for i in range(8):
            name='trial-'+str(i)+'.json';a=file_record(oldnative/name);b=file_record(newnative/name)
            matches.append(dict(name=name,original=a,current=b,equal_bytes=a['size']==b['size']and a['sha256']==b['sha256'],complete_time_series_in_JSON=True))
        write(M/'baseline-comparison.json',dict(files=matches,all8_equal=all(r['equal_bytes']for r in matches),counts={k:metrics['pooled_counts'][k]for k in ['TP','FP','FN','TN']},model_revision=q['model_revision'],threshold=q['threshold'],baseline_manifest=q['completed_manifest'],new_Train=False,new_threshold_selection=False,new_Native_calls=0,original_failed_controller_not_relabelled=True,scope='complete JSON observations include all recorded time-series channels; no separate CSV is produced by this recognition mode'))
        require(all(r['equal_bytes']for r in matches),'refresh_baseline_observations_differ')
        shutil.copyfile(q['source_job']['path'],P/'job.json');del original,metrics,observations,spec;gc.collect()

        fixture=P/'fixture';fixture.mkdir();shutil.copyfile(q['source_job']['path'],fixture/'job.json');shutil.copyfile(M/'runtime.json',fixture/'runtime.json')
        (P/'tmp').mkdir();os.environ['TMPDIR']=str(P/'tmp');tempfile.tempdir=None;os.environ['TIMELEARNER_ITI_SOURCE']=str(fixture)
        names=['Scripts.StructTrain.TimeLearner.tests.'+n for n in q['test_modules']]
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
        report=dict(testsRun=tests.testsRun,expected_tests=30,skipped=len(tests.skipped),failures=len(tests.failures),errors=len(tests.errors),
            new_Native_calls_in_design_tests=0);write(M/'tests.json',report)
        require(tests.testsRun==30 and not(tests.skipped or tests.failures or tests.errors),'refresh_design_tests_not_accepted')
        guard();require(_source_snapshot(A,q['actor_commit'])==actor_before,'refresh_actor_changed')
        for key in ['old_runtime','source_job','source_model','source_manifest']:
            require(file_record(Path(q[key]['path']))==q[key],'refresh_final_input_changed:'+key)
        verify_runtime(current);write(M/'Python-final-mapping.json',loaded_process_files(os.getpid(),Path(sys.executable)))
        write(M/'terminal.json',dict(execution='completed',validity='valid',original_runtime_unchanged=True,
            runtime=file_record(M/'runtime.json'),platform_change=q['platform_change'],tests=file_record(M/'tests.json'),
            exact_eight_pattern_comparison=file_record(M/'baseline-comparison.json'),all_native_groups_closed=closed(),
            all8_baseline_observations_identical=True,new_Native_calls=0,original_failed_controller_not_relabelled=True,new_scientific_Train=False,whole_plan_matrix_accepted=False,scientific_verdict=None))
    except BaseException as e:
        write(M/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
    finally:
        finished.set()
        if watcher is not None:watcher.join(timeout=10)
        if lease is not None and closed():
            outputs.release();pool.release(lease['token'],note='Platform baseline and declarations stopped; the sole Native group is closed. Retain all outputs.')

if __name__=='__main__':main(sys.argv[1])
