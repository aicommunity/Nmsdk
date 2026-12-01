"""Run the declared two-case Ns search after its predecessor closes.

Frozen SDK/actor files are never edited. The two small new production modules
are bound in the private control Git, together with the original cold job.
Whole Train histories are retained for the separate full-primary audit.
"""
from pathlib import Path
import gc
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import unittest


def validate_request(q):
    fields = set(('kind schema_version job_id unit base actor actor_commit data_root sdk runtime '
        'control_sources after_job after_unit after_invocation maximum_wait_seconds '
        'minimum_root_free_bytes minimum_data_free_bytes maximum_metadata_bytes '
        'maximum_output_bytes maximum_case_bytes maximum_campaign_seconds native_wall_seconds '
        'worker_sha256').split())
    if (type(q) is not dict or set(q) != fields or
            q['kind'] != 'timelearner_Classic_Ns_length_comparison_worker' or
            type(q['schema_version']) is not int or q['schema_version'] != 1):
        raise ValueError('Ns_comparison_request_schema')
    for key in ('job_id','after_job'):
        if type(q[key]) is not str or re.fullmatch('[A-Za-z][A-Za-z0-9_-]{1,79}',q[key]) is None:
            raise ValueError('Ns_comparison_request_identity:'+key)
    if (q['base'] != '/home/user/timelearner-refactor' or
            q['data_root'] != '/mnt/disk2tb/Nmsdk-StructTrainExpData' or
            q['unit'] != 'timelearner-'+q['job_id'] or
            q['after_unit'] != 'timelearner-'+q['after_job']+'.service' or
            re.fullmatch('[0-9a-f]{32}',q['after_invocation']) is None or
            re.fullmatch('[0-9a-f]{40}',q['actor_commit']) is None):
        raise ValueError('Ns_comparison_request_worker_or_dependency')
    for key in ('maximum_wait_seconds','maximum_campaign_seconds','native_wall_seconds',
                'minimum_root_free_bytes','minimum_data_free_bytes','maximum_metadata_bytes',
                'maximum_output_bytes','maximum_case_bytes'):
        if type(q[key]) is not int or q[key] <= 0:
            raise ValueError('Ns_comparison_positive_limit:'+key)
    if (q['maximum_wait_seconds'] > 86400 or q['maximum_campaign_seconds'] > 7*86400 or
            q['native_wall_seconds'] > 36000 or q['minimum_root_free_bytes'] < 2*1024**3 or
            q['minimum_data_free_bytes'] < 32*1024**3 or
            q['maximum_metadata_bytes'] > 64*1024**2 or
            q['maximum_output_bytes'] > 24*1024**3 or
            q['maximum_case_bytes'] > q['maximum_output_bytes']):
        raise ValueError('Ns_comparison_declared_limit_scope')
    if set(q['control_sources']) != {'worker.py','ns_length_comparison.py',
                                    'test_ns_length_comparison.py','source-job.json'}:
        raise ValueError('Ns_comparison_control_file_set')
    for name,record in [*q['control_sources'].items(),('runtime',q['runtime'])]:
        if (type(record) is not dict or set(record) != {'path','size','sha256'} or
                not Path(record['path']).is_absolute() or type(record['size']) is not int or
                record['size'] <= 0 or re.fullmatch('[0-9a-f]{64}',record['sha256']) is None):
            raise ValueError('Ns_comparison_source_binding:'+name)
    if q['worker_sha256'] != q['control_sources']['worker.py']['sha256']:
        raise ValueError('Ns_comparison_worker_binding')
    return q


def run(request):
    sys.dont_write_bytecode = True
    request = Path(request).resolve(strict=True)
    controls = request.parent
    q = validate_request(json.loads(request.read_bytes()))
    base, actor, data = (Path(q[k]) for k in ('base', 'actor', 'data_root'))
    meta = base/'readbacks'/q['job_id']
    output = data/'experiments/timelearner'/q['job_id']
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes, _source_snapshot
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.runtime import applied_loader_environment, file_record, source_closure

    def need(value, reason):
        if not value:
            raise RuntimeError(reason)

    def write(path, value):
        return write_json_record(path, value, output_root=meta)['file']

    need(sys.platform == 'linux' and controls == base/'requests'/q['job_id'] and
         base == Path('/home/user/timelearner-refactor') and not meta.exists() and not output.exists(),
         'Ns_comparison_control_or_output_scope')
    for name, record in q['control_sources'].items():
        need(Path(name).name == name and file_record(controls/name) == record,
             'Ns_comparison_control_source_changed:'+name)
    need(json.loads((data/'data.root.json').read_bytes())['storage_id'] ==
         '53aa6baa-14da-4688-b16c-7bbd52b8dae3', 'Ns_comparison_data_marker')
    begun = time.monotonic()
    dependency = base/'readbacks'/q['after_job']
    while True:
        need(time.monotonic()-begun < q['maximum_wait_seconds'] and
             not (controls/'cancel.request').exists(), 'Ns_comparison_dependency_wait_or_cancel')
        need(not (dependency/'failure.json').exists(), 'Ns_comparison_predecessor_failed')
        state = subprocess.check_output(['systemctl','--user','show',q['after_unit'],
            '-p','MainPID','-p','ControlGroup','-p','InvocationID'], text=True)
        fields = dict(line.split('=',1) for line in state.splitlines() if '=' in line)
        group = Path('/sys/fs/cgroup')/fields.get('ControlGroup','').lstrip('/')/'cgroup.procs'
        live = fields.get('MainPID','0') != '0' or bool(fields.get('ControlGroup')) and group.is_file() and bool(group.read_text().split())
        if live:
            need(fields['InvocationID'] == q['after_invocation'], 'Ns_comparison_predecessor_replaced')
        elif (dependency/'terminal.json').is_file():
            need(json.loads((dependency/'terminal.json').read_bytes())['execution'] == 'completed',
                 'Ns_comparison_predecessor_not_completed')
            break
        time.sleep(10)
    pool = Reservations.open_existing(base/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(base/'resource-reservations-disk2tb.sqlite3')
    while pool.inspect()['reserved']['slots']:
        need(time.monotonic()-begun < q['maximum_wait_seconds'] and
             not (controls/'cancel.request').exists(), 'Ns_comparison_real_slot_wait')
        time.sleep(10)
    need(shutil.disk_usage(base).free >= q['minimum_root_free_bytes']+q['maximum_metadata_bytes'] and
         shutil.disk_usage(data).free >= q['minimum_data_free_bytes']+q['maximum_output_bytes'],
         'Ns_comparison_disk_admission')
    runtime_path = Path(q['runtime']['path'])
    need(file_record(runtime_path) == q['runtime'], 'Ns_comparison_runtime_changed')
    runtime = json.loads(runtime_path.read_bytes())
    verify_runtime(runtime)
    need(source_closure(Path(q['sdk'])) == runtime['source_closure'], 'Ns_comparison_compiled_source_changed')
    before = _source_snapshot(actor, q['actor_commit'])
    resources = [(controls,'read'),(actor,'read'),(Path(q['sdk']),'read'),
                 (Path(runtime['executable']['path']).parent,'read'),(meta,'write')]
    lease = pool.reserve(q['job_id'], coalesce_resource_requests([
        dict(path=str(p),access=a) for p,a in resources]), ttl_seconds=1200,
        demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=q['maximum_metadata_bytes']))
    disk_lease = None
    stopped = threading.Event()
    errors, children, results = [], [], []
    lock = threading.RLock()
    active = [None]
    started = time.monotonic()
    try:
        disk_lease = volume.reserve(q['job_id']+'-data', [dict(path=str(output),access='write')],
            ttl_seconds=1200, demands=dict(disk_bytes=q['maximum_output_bytes']))
        meta.mkdir(); output.mkdir()
        write(meta/'owner.json', dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),calculation_output=str(output)))
        last_check = [0.]

        def guard(state=None):
            with lock:
                now = time.monotonic()
                if state is not None and now-last_check[0] < 2:
                    return
                last_check[0] = now
                need(not errors and not (controls/'cancel.request').exists(), 'Ns_comparison_monitor_or_cancel')
                need(now-started < q['maximum_campaign_seconds'], 'Ns_comparison_campaign_wall_limit')
                need(shutil.disk_usage(base).free >= q['minimum_root_free_bytes'] and
                     shutil.disk_usage(data).free >= q['minimum_data_free_bytes'], 'Ns_comparison_disk_floor')
                need(_allocated_output_bytes(meta) <= q['maximum_metadata_bytes'] and
                     _allocated_output_bytes(output) <= q['maximum_output_bytes'], 'Ns_comparison_output_limit')
                if active[0] is not None and active[0].exists():
                    need(_allocated_output_bytes(active[0]) <= q['maximum_case_bytes'], 'Ns_comparison_case_limit')
                pool.heartbeat(lease['token'],ttl_seconds=1200)
                volume.heartbeat(disk_lease['token'],ttl_seconds=1200)

        def watch():
            while not stopped.wait(10):
                try:
                    guard()
                except BaseException as error:
                    errors.append(dict(reason=repr(error),traceback=traceback.format_exc()))
                    import _thread
                    _thread.interrupt_main()
                    return

        thread = threading.Thread(target=watch,daemon=True); thread.start()
        import Scripts.StructTrain.TimeLearner.tests
        loaded = []
        for fullname, name in (
            ('Scripts.StructTrain.TimeLearner.ns_length_comparison','ns_length_comparison.py'),
            ('Scripts.StructTrain.TimeLearner.tests.test_ns_length_comparison','test_ns_length_comparison.py')):
            need(fullname not in sys.modules, 'Ns_comparison_module_already_loaded')
            spec = importlib.util.spec_from_file_location(fullname, controls/name)
            module = importlib.util.module_from_spec(spec); sys.modules[fullname] = module
            spec.loader.exec_module(module)
            loaded.append(module)
        os.environ['TIMELEARNER_NS_COLD_JOB'] = str(controls/'source-job.json')
        suite = unittest.defaultTestLoader.loadTestsFromModule(loaded[1])
        log = io.StringIO(); tested = unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
        write(meta/'declaration-tests.json', dict(testsRun=tested.testsRun,failures=len(tested.failures),
            errors=len(tested.errors),skipped=len(tested.skipped),log=log.getvalue(),new_Native_calls=0))
        need(tested.wasSuccessful() and tested.testsRun == 4 and not tested.skipped,
             'Ns_comparison_declaration_gate_failed')
        from Scripts.StructTrain.TimeLearner.ns_length_comparison import declare_pair
        original = json.loads((controls/'source-job.json').read_bytes())
        declared = declare_pair(original,q['job_id'],candidate_limit=32,probe_limit=480,length_proposals=8)
        paths = {}
        for case in declared['cases']:
            paths[case['role']] = meta/(case['role']+'-job.json')
            write(paths[case['role']],case['job'])
        write(meta/'experiment-declaration.json',declared)
        # Native readbacks precede both Train calls. They verify the same
        # initial graph, not merely equal scalar configuration declarations.
        initial = None
        policy = dict(kind='timelearner_native_process_policy',schema_version=1,
                      backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True)
        for case in declared['cases']:
            role = case['role']; dest = output/(role+'-preflight'); children.append(dest/'process/contained')
            active[0] = dest
            result = run_job('preflight',paths[role],None,runtime_path,dest,900,process_policy=policy,monitor=guard)
            need(result['execution'] == 'completed' and result['validity'] == 'valid','Ns_comparison_native_preflight_failed')
            value = json.loads((dest/'native/initial-state.json').read_bytes())
            current = dict(identity=value['identity'],parameters=value['parameters'])
            if initial is None: initial = current
            need(current == initial,'Ns_comparison_initial_graphs_differ')
        from Scripts.StructTrain.TimeLearner.prepared_count_training import factor_control_job
        factor = factor_control_job(declared['cases'][0]['job'])
        path = meta/'Ns2-control-job.json'; write(path,factor)
        dest = output/'Ns2-control'; active[0] = dest; children.append(dest/'process/contained')
        result = run_job('preflight',path,None,runtime_path,dest,900,process_policy=policy,monitor=guard)
        value = json.loads((dest/'native/initial-state.json').read_bytes())
        need(result['execution'] == 'completed' and result['validity'] == 'valid' and
             value['parameters'][0]['synapses'] == 2 and
             len(value['identity']['model']['nodes']) > len(initial['identity']['model']['nodes']),
             'Ns_comparison_effective_Ns_control_failed')
        write(meta/'preflight-accepted.json',dict(matched_cold_graphs=True,real_Ns2_control=True,
            initial=initial,source_observations_imported=False,training_started=False))
        for case in declared['cases']:
            role = case['role']; dest = output/(role+'-train'); dest.mkdir()
            active[0] = dest; children.append(dest/'process/contained')
            progress = meta/'progress.pending.json'
            write(progress,dict(phase='native-cold-train',role=role,completed_cases=len(results),calculation_output=str(output)))
            os.replace(progress,meta/'progress.json')
            with applied_loader_environment(runtime):
                executed = execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-train',str(paths[role]),
                    '--timelearner-output',str(dest/'native')],Path(runtime['executable']['path']).parent,
                    dest/'process',q['native_wall_seconds'],memory_bytes=8*1024**3,tasks=64,
                    cooperative_capture=True,monitor=guard)
            write(meta/(role+'-process-result.json'),executed)
            need(executed['all_processes_closed'] and executed['runtime_provenance']=='loaded_files_captured',
                 'Ns_comparison_native_group_or_capture_not_closed')
            need(executed['execution']=='completed','Ns_comparison_native_execution_failed')
            execution = json.loads((dest/'native/execution.json').read_bytes())
            need(execution['sha256']==digest({k:v for k,v in execution.items()if k!='sha256'}) and
                 execution['job_sha256']==case['job_sha256'],'Ns_comparison_native_execution_binding')
            actual = json.loads((dest/'native/initial-state.json').read_bytes())
            need(dict(identity=actual['identity'],parameters=actual['parameters'])==initial and
                 actual['configuration_sha256']==digest(case['job']['configuration']),
                 'Ns_comparison_Train_initial_model_changed')
            row = dict(role=role,native_execution='completed',training_outcome=execution.get('training_outcome'),
                declared_native_execution=execution['execution'],
                execution=file_record(dest/'native/execution.json'),actual_initial_model_verified=True,
                full_primary_audit_complete=False,training_certificate_verified=False,scientific_verdict=None)
            write(meta/(role+'-closed.json'),row);results.append(row);gc.collect();guard()
        need(_source_snapshot(actor,q['actor_commit'])==before and file_record(runtime_path)==q['runtime'] and
             source_closure(Path(q['sdk']))==runtime['source_closure'],'Ns_comparison_final_source_changed')
        write(meta/'terminal.json',dict(execution='completed',cases=results,actual_output=str(output),
            same_runtime_used=True,new_cold_Train_attempts=2,full_primary_audit_complete=False,
            recognition_not_performed=True,scientific_verdict=None))
    except BaseException as error:
        if meta.exists():
            write(meta/'failure.json',dict(reason=repr(error),traceback=traceback.format_exc(),
                completed_cases=results,monitor_errors=errors,no_automatic_retry=True))
        raise
    finally:
        stopped.set()
        if 'thread' in locals(): thread.join(15)
        closed = all(not(p/'request.json').exists() or inspect(p)['all_processes_closed'] for p in children)
        if closed:
            if disk_lease: volume.release(disk_lease['token'],note='Ns comparison child groups closed; primary data retained.')
            pool.release(lease['token'],note='Ns comparison ended; full audit and recognition remain separate.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: run_ns_length_comparison.py REQUEST')
    run(sys.argv[1])
