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
    require(q['kind']=='timelearner_platform_runtime_baseline_and_design_gate'and q['schema_version']==4 and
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
    native=P/'baseline/process/contained';started=time.monotonic();lock=threading.Lock()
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
                if not closed():stop(native)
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
        old=load(q['old_runtime']['path']);require(old['loaded_process_files']is None,'refresh_expected_unlaunched_runtime')
        require(source_closure(Path(q['sdk_source']))==old['source_closure'],'refresh_SDK_source_changed')
        for key in ['executable','app_ini','compiler']:
            require(all(file_record(Path(old[key]['path']))[k]==old[key][k]for k in ['path','size','sha256']),
                'refresh_compiled_binary_resource_or_compiler_changed:'+key)
        current=copy.deepcopy(old)
        with _environment({k:old['loader_environment'].get(k)for k in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
            current['resolved_libraries']=resolved_libraries(Path(old['executable']['path']))
        before={r['path']:r for r in old['resolved_libraries']};after={r['path']:r for r in current['resolved_libraries']}
        require(set(before)==set(after),'refresh_dependency_set_changed');changed=[]
        for path,r in before.items():
            if r==after[path]:continue
            require(Path(path).is_relative_to('/usr/lib')or Path(path).is_relative_to('/lib'),'refresh_non_system_library_changed:'+path)
            require(not Path(path).name.startswith(('libNmsdk','libRdk','librdk')),'refresh_project_library_changed:'+path)
            changed.append(dict(before=r,after=after[path]))
        require(changed,'refresh_requires_recorded_platform_change')
        current['runtime_identity']=runtime_content_identity(current);current['runtime_fingerprint']=digest_json(current['runtime_identity'])
        verify_runtime(current);write(M/'runtime.json',current)
        write(M/'platform-change.json',dict(changed_libraries=changed,project_binary_resources_and_compiler_unchanged=True,
            old_runtime=q['old_runtime'],new_runtime=file_record(M/'runtime.json'),old_runtime_not_modified=True,
            Python_current_mapping_files=loaded_process_files(os.getpid(),Path(sys.executable)),scientific_equivalence_not_yet_attested=True))
        shutil.copyfile(q['source_job']['path'],P/'job.json');require(file_record(P/'job.json')['sha256']==q['source_job']['sha256'],'refresh_job_copy_changed')
        result=run_job('physical-model-evaluate',P/'job.json',Path(q['source_model']['path']),M/'runtime.json',P/'baseline',
            q['native_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,
                backend='bound_cgroup',memory_bytes=q['native_memory_bytes'],tasks=64,cooperative_capture=True),
            job_source_transport=TRANSPORT,monitor=guard)
        require(result['execution']=='completed'and result['validity']=='valid'and result['analysis']['frozen_model_verified']and closed(),
            'refresh_actual_baseline_incomplete')
        metrics=result['analysis']['metrics'];require(metrics['model_revision']==q['model_revision']and metrics['effective_threshold']==q['threshold'],
            'refresh_frozen_model_or_threshold_changed')
        oldnative=Path(q['source_job']['path']).parent;newnative=P/'baseline/native';matches=[]
        for i in range(8):
            for suffix in ['.json','.csv']:
                name='trial-'+str(i)+suffix;a=file_record(oldnative/name);b=file_record(newnative/name)
                matches.append(dict(name=name,original=a,current=b,equal_bytes=a['size']==b['size']and a['sha256']==b['sha256']))
        write(M/'baseline-comparison.json',dict(files=matches,all16_equal=all(r['equal_bytes']for r in matches),
            counts={k:metrics['pooled_counts'][k]for k in ['TP','FP','FN','TN']},model_revision=q['model_revision'],threshold=q['threshold'],
            baseline_manifest=file_record(P/'baseline/run-manifest.json'),new_Train=False,new_threshold_selection=False,
            scope='exact original eight-pattern fixed-model control; no universal platform equivalence'))
        require(all(r['equal_bytes']for r in matches),'refresh_baseline_primary_bytes_differ')
        del result,metrics;gc.collect()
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
            runtime=file_record(M/'runtime.json'),platform_change=file_record(M/'platform-change.json'),tests=file_record(M/'tests.json'),
            exact_eight_pattern_comparison=file_record(M/'baseline-comparison.json'),all_native_groups_closed=closed(),
            all16_baseline_primary_files_identical=True,new_scientific_Train=False,whole_plan_matrix_accepted=False,scientific_verdict=None))
    except BaseException as e:
        write(M/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
    finally:
        finished.set()
        if watcher is not None:watcher.join(timeout=10)
        if not closed():stop(native)
        if lease is not None and closed():
            outputs.release();pool.release(lease['token'],note='Platform baseline and declarations stopped; the sole Native group is closed. Retain all outputs.')

if __name__=='__main__':main(sys.argv[1])
