"""Run declared cold model comparisons with native scheduling and external data.

This coordinator changes no learning algorithm. Native preflights must establish
the matched cold graphs before a Train starts. A closed Train remains pending
independent primary-history analysis; exit status never proves convergence.
"""
from pathlib import Path
from copy import deepcopy
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def run(controls):
    sys.dont_write_bytecode = True
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    controls = Path(controls).resolve(strict=True)
    q = load(controls/'request.json')
    base = Path(q['execution_root'])
    data = Path(q['data_root'])
    output = Path(q['output'])
    metadata = Path(q['metadata'])
    version = q.get('schema_version')
    assert type(version) is int and version in (1,2,3)
    assert sys.platform == 'linux' and base in (Path('/home/user/timelearner-refactor'),Path('/media/user/Data/TimeLearnerRefactor'),Path('/home/user/Nmsdk-experiments'))
    assert version != 1 or base == Path('/home/user/timelearner-refactor')
    assert base != Path('/home/user/Nmsdk-experiments') or version == 3
    assert controls.parent == base/('controls'if version==1 else'requests') and metadata.parent == base/'readbacks'
    assert data == Path('/mnt/disk2tb/Nmsdk-StructTrainExpData')
    assert data.resolve(strict=True) == data
    marker = load(data/'data.root.json')
    assert marker['storage_id'] == '53aa6baa-14da-4688-b16c-7bbd52b8dae3'
    assert marker['not_an_archive_root_alias']
    assert q['kind'] == 'timelearner_linux_cold_mode_matrix'
    assert re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{1,79}', q['job_id'])
    assert q['job_id'] == controls.name and q['unit'] == 'timelearner-'+controls.name
    assert output.parent == data/'experiments/timelearner'
    assert not output.exists() and not metadata.exists()
    actor = Path(q['actor'])
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, applied_loader_environment
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job, run_job
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import inspect, stop
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    assert file_record(Path(__file__))['sha256'] == q['worker_sha256']
    if version==3:
        assert file_record(controls/'frequency_comparison.py')['sha256']==q['frequency_helper_sha256']
        from frequency_comparison import retime_declared_cold_job
    request_sha256 = file_record(controls/'request.json')['sha256']
    actor_before = _source_snapshot(actor, q['actor_commit'])
    metadata.mkdir()
    output.mkdir(parents=True)
    write(metadata/'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    write(output/'request.json', q)
    registry = volume_registry = lease = volume_lease = None
    monitor_stop = threading.Event()
    thread = None
    errors = []
    children = []
    active = [None]
    last_guard = [0.0]
    phase_lock = threading.RLock()

    def namespace(sdk):
        rows = {}
        for folder, directories, files in os.walk(sdk):
            directories[:] = [n for n in directories if n != '.git']
            for name in files:
                if name == '.git':
                    continue
                p = Path(folder)/name
                assert not p.is_symlink()
                r = file_record(p)
                rows[p.relative_to(sdk).as_posix()] = dict(size=r['size'],sha256=r['sha256'])
        return rows

    def _guard(state=None, *, force=False):
        assert not errors
        if not force and time.monotonic()-last_guard[0] < 10:
            return
        assert file_record(controls/'request.json')['sha256'] == request_sha256, 'cold_matrix_controls_changed'
        assert shutil.disk_usage(base).free >= q['minimum_root_free_bytes'], 'cold_matrix_root_floor'
        assert shutil.disk_usage(data).free >= q['minimum_data_free_bytes'], 'cold_matrix_data_floor'
        assert _allocated_output_bytes(metadata) <= q['maximum_root_new_bytes'], 'cold_matrix_metadata_ceiling'
        if active[0] is not None and active[0].exists():
            assert _allocated_output_bytes(active[0]) <= q['maximum_case_bytes'], 'cold_matrix_case_ceiling'
        if lease is not None:
            registry.heartbeat(lease['token'], ttl_seconds=600)
        if volume_lease is not None:
            volume_registry.heartbeat(volume_lease['token'], ttl_seconds=600)
        last_guard[0] = time.monotonic()

    def guard(state=None, *, force=False):
        with phase_lock:
            _guard(state, force=force)

    def watched():
        while not monitor_stop.wait(10):
            try:
                guard()
            except BaseException as error:
                errors.append(str(error))
                write(metadata/'resource-limit.json', dict(error=str(error), only_owned_native_children_stopped=True))
                for child in list(children):
                    if (child/'request.json').exists():
                        stop(child)
                return

    def stage_directory(name):
        nonlocal volume_lease
        assert volume_lease is None
        p = output/name
        assert not p.exists()
        with phase_lock:
            volume_lease = volume_registry.reserve(q['job_id']+'-'+name,
                [dict(path=str(p), access='write')], ttl_seconds=600,
                demands=dict(disk_bytes=q['maximum_case_bytes']))
            active[0] = p
            guard(force=True)
        return p

    def finish_stage():
        nonlocal volume_lease
        assert all(inspect(p)['all_processes_closed'] for p in children if (p/'request.json').is_file())
        with phase_lock:
            volume_registry.release(volume_lease['token'], note='Declared native stage closed; retained primary bytes remain inventoried by matrix output')
            volume_lease = None
            active[0] = None

    try:
        dependency = Path(q['native_gate_output'])
        started = time.monotonic()
        while True:
            assert time.monotonic()-started < q['maximum_gate_wait_seconds'], 'cold_matrix_gate_wait_budget'
            if (dependency/'failure.json').exists():
                raise RuntimeError('cold_matrix_native_gate_failed:'+load(dependency/'failure.json')['error'])
            r = subprocess.run(['systemctl','--user','show',q['native_gate_unit'],'-p','LoadState','-p','MainPID','-p','ControlGroup','-p','InvocationID'],capture_output=True,text=True,check=True)
            s = dict(v.split('=',1) for v in r.stdout.splitlines() if '=' in v)
            group = Path('/sys/fs/cgroup')/s.get('ControlGroup','').lstrip('/')/'cgroup.procs'
            live = s.get('LoadState') == 'loaded' and (s.get('MainPID') not in (None,'0') or bool(s.get('ControlGroup')) and group.is_file() and bool(group.read_text().split()))
            if live:
                assert s['InvocationID'] == q['native_gate_invocation'], 'cold_matrix_gate_replaced'
            if not live and (dependency/'terminal.json').exists():
                g = load(dependency/'terminal.json')
                assert g['paired_complete_native_library_gates'] and g['candidate_failures'] == 0
                assert g['cases_per_variant'] == 34 and g['all_owned_native_groups_closed']
                write(metadata/'native-gate-accepted.json', dict(terminal=file_record(dependency/'terminal.json'), kernel=s))
                break
            time.sleep(10)
        runtimes = {k:load(Path(v)) for k,v in q['runtimes'].items()}
        sources = {k:Path(v) for k,v in q['sources'].items()}
        assert set(sources) == set(runtimes) == ({'baseline','candidate'}if version==1 else{'candidate'})
        expected = {}
        for v,sdk in sources.items():
            verify_runtime(runtimes[v])
            assert source_closure(sdk) == runtimes[v]['source_closure']
            expected[v] = load(Path(q['source_namespaces'][v]))
            assert namespace(sdk) == expected[v]
        if version==1:
            expected_names={'candidate-Classic-Rs','baseline-Classic-Rs','candidate-Branch-Rs','baseline-Branch-Rs','candidate-Classic-Ns','candidate-Branch-Ns'}
        elif version==2:
            expected_names={'candidate-'+topology+'-Ns-'+policy for topology in ['Classic','Branch']for policy in ['legacy','geometry2']}
        else:
            expected_names={'candidate-'+topology+'-Rs-'+str(frequency)+'Hz'for topology in ['Classic','Branch']for frequency in [2000,20000]}
        assert len(q['cases'])==len(expected_names) and {r['name']for r in q['cases']}==expected_names
        jobs = {}
        common_signature = None
        for row in q['cases']:
            p = controls/row['job_file']
            assert p.parent == controls and file_record(p)['sha256'] == row['sha256']
            job = load(p); validate_job('train',job)
            assert job['configuration']['search']['maximum_candidates_per_input'] == q['common_local_candidate_cap']
            assert job['configuration']['maximum_wall_seconds'] == q['common_native_training_wall_seconds']
            frequency=job['configuration']['model']['frequency_hz']
            assert type(frequency) is int and frequency in ([2000,20000]if version==3 else[2000])
            if version==3:
                assert row['frequency_hz']==frequency and row['name'].endswith('-'+str(frequency)+'Hz')
            assert row['variant'] in sources
            assert row['variant'] in row['name']
            assert job['configuration']['model']['branch'] == ('Branch' in row['name'])
            assert job['configuration']['model']['normalization'] == ('N0' if version==2 or row['name'].endswith('-Ns') else 'N1')
            if version==2:
                policy=0 if row['name'].endswith('-legacy')else 2
                assert row['n0_length_proposals']==policy
                assert job['configuration']['search'].get('maximum_n0_length_proposals',0)==policy
            if version==3:
                signature,clock_report=retime_declared_cold_job(job,2000,job['configuration']['run_id'])
                write(metadata/(row['name']+'-sampling-normalization.json'),clock_report)
            else:
                signature = deepcopy(job)
            for key in ['sha256','owner_class']:
                signature.pop(key)
            config = signature['configuration'];config.pop('run_id')
            for key in ['branch','allocated_cable_lengths','normalization']:
                config['model'].pop(key)
            config['search'].pop('maximum_n0_length_proposals',None)
            for bound in config['search']['bounds']:
                for key in ['minimum_synapses','maximum_synapses','minimum_resistance','maximum_resistance']:
                    bound.pop(key)
            if common_signature is None:
                common_signature = signature
            else:
                assert signature == common_signature, 'cold_matrix_undeclared_other_factor_changed'
            jobs[row['name']] = job
        assert shutil.disk_usage(base).free >= q['minimum_root_free_bytes']+q['maximum_root_new_bytes']
        assert shutil.disk_usage(data).free >= q['minimum_data_free_bytes']+q['maximum_case_bytes']*(2*len(q['cases'])+2)
        registry = Reservations.open_existing(Path(q['registry']))
        volume_registry = Reservations.open_existing(Path(q['volume_registry']))
        assert volume_registry.disk_root == data
        lease = registry.reserve(q['job_id'], [dict(path=str(p),access=a) for p,a in [(actor,'read'),(controls,'read'),(metadata,'write'),*[(p,'read') for p in sources.values()],*[(Path(v['executable']['path']).parent,'read') for v in runtimes.values()]]], ttl_seconds=600, demands=dict(slots=1,memory_bytes=q['controller_memory_bytes']+q['native_memory_bytes'],disk_bytes=q['maximum_root_new_bytes']))
        write(metadata/'reservation.json', lease)
        thread = threading.Thread(target=watched,daemon=True);thread.start()
        identities = {}
        # Read all six effective cold graphs before starting any training.
        for row in q['cases']:
            name = row['name']; p = stage_directory(name+'-preflight')
            children.append(p/'process/contained')
            result = run_job('preflight', controls/row['job_file'], None, Path(q['runtimes'][row['variant']]), p,
                q['preflight_wall_seconds'], process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=q['native_memory_bytes'],tasks=128,cooperative_capture=True))
            assert result['validity'] == 'valid' and result['execution'] == 'completed'
            initial = load(p/'native/initial-state.json')
            assert initial['training_started'] is False and initial['identity']['valid']
            topology = 'Branch' if jobs[name]['configuration']['model']['branch'] else 'Classic'
            identity = dict(identity=initial['identity'],parameters=initial['parameters'])
            identity_key=topology+('-'+str(jobs[name]['configuration']['model']['frequency_hz'])+'Hz'if version==3 else'')
            if version==3:
                requested=jobs[name]['configuration']['model']['frequency_hz']
                nodes=initial['identity']['model']['nodes']
                assert nodes and all(node['frequency_hz']==str(requested)for node in nodes), 'cold_matrix_effective_child_frequency_mismatch'
            if identity_key in identities:
                assert identity == identities[identity_key], 'cold_matrix_normalization_or_version_changed_cold_graph'
            identities[identity_key] = identity
            finish_stage()
        if version==3:
            # The declared intervention is clock rate. Compare the actual static
            # graph after removing only its two explicit clock representations.
            for topology in ['Classic','Branch']:
                models=[]
                for frequency in [2000,20000]:
                    identity=deepcopy(identities[topology+'-'+str(frequency)+'Hz'])
                    model=identity['identity']['model']
                    for node in model['nodes']:
                        node.pop('frequency_hz')
                        node['parameters'].pop('TimeStep',None)
                    models.append(dict(model=model,parameters=identity['parameters']))
                assert models[0]==models[1], 'cold_matrix_frequency_changed_other_static_physics'
        # A real factor control confirms that an Ns intervention builds extra synapses.
        from Scripts.StructTrain.TimeLearner.prepared_count_training import factor_control_job
        for topology in ['Classic','Branch']:
            if version==3:
                continue
            row = next(r for r in q['cases'] if jobs[r['name']]['configuration']['model']['normalization']=='N0'and jobs[r['name']]['configuration']['model']['branch']==(topology=='Branch'))
            control = factor_control_job(jobs[row['name']]); job_path = metadata/(topology+'-Ns2-control.json');write(job_path,control)
            p = stage_directory(topology+'-Ns2-control');children.append(p/'process/contained')
            result = run_job('preflight',job_path,None,Path(q['runtimes']['candidate']),p,q['preflight_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=q['native_memory_bytes'],tasks=128,cooperative_capture=True))
            assert result['execution']=='completed' and result['validity']=='valid'
            initial=load(p/'native/initial-state.json')
            assert initial['parameters'][0]['synapses']==2
            assert len(initial['identity']['model']['nodes'])>len(identities[topology]['identity']['model']['nodes'])
            finish_stage()
        write(metadata/'preflight-accepted.json',dict(cold_identities=identities,
            **({'all_six_version_and_normalization_cold_graphs_matched':True}if version==1 else{'all_four_count_policy_cold_graphs_matched':True}if version==2 else{'all_four_effective_frequency_graphs_verified':True,'static_physics_identical_except_explicit_clock_fields':True}),
            two_native_Ns2_controls_verified=version!=3,training_started=False,scientific_verdict=None))
        results=[]
        for row in q['cases']:
            name=row['name'];p=stage_directory(name);p.mkdir();write(p/'job.json',jobs[name]);children.append(p/'process/contained')
            assert file_record(controls/row['job_file'])['sha256']==row['sha256']
            progress=metadata/'progress.pending';write(progress,dict(stage='native-cold-training',case=name,variant=row['variant'],completed_cases=len(results)));os.replace(progress,metadata/'progress.json')
            runtime=runtimes[row['variant']]
            with applied_loader_environment(runtime):
                result=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-train',str(p/'job.json'),'--timelearner-output',str(p/'native')],Path(runtime['executable']['path']).parent,p/'process',q['native_wall_seconds'],memory_bytes=q['native_memory_bytes'],tasks=128,cooperative_capture=True,monitor=guard)
            assert result['all_processes_closed']
            recorded=load(p/'native/execution.json') if(p/'native/execution.json').is_file()else None
            if recorded is not None:
                assert recorded['sha256']==digest({k:v for k,v in recorded.items()if k!='sha256'})
                assert recorded['job_sha256']==jobs[name]['sha256']
            initial=load(p/'native/initial-state.json')if(p/'native/initial-state.json').is_file()else None
            topology='Branch'if jobs[name]['configuration']['model']['branch']else'Classic'
            identity_key=topology+('-'+str(jobs[name]['configuration']['model']['frequency_hz'])+'Hz'if version==3 else'')
            initial_verified=initial is not None and initial['training_started']is False and dict(identity=initial['identity'],parameters=initial['parameters'])==identities[identity_key] and initial['configuration_sha256']==digest(jobs[name]['configuration'])
            ready=recorded is not None and initial_verified and result.get('runtime_provenance')=='loaded_files_captured' and result['execution']in('completed','process_error')
            record=dict(case=name,execution=result['execution'],runtime_provenance=result.get('runtime_provenance'),validity='pending_full_primary_audit'if ready else'invalid_execution',actual_Train_initial_graph_verified=initial_verified,native_execution=recorded,full_primary_audit_complete=False,training_certificate_verified=False,scientific_verdict=None)
            write(metadata/(name+'-closed.json'),record);results.append(record);finish_stage()
        for v,sdk in sources.items():
            assert namespace(sdk)==expected[v] and source_closure(sdk)==runtimes[v]['source_closure']
        assert _source_snapshot(actor,q['actor_commit'])==actor_before
        assert file_record(controls/'request.json')['sha256']==request_sha256
        assert all(file_record(controls/r['job_file'])['sha256']==r['sha256']for r in q['cases'])
        write(metadata/'terminal.json',dict(execution='completed',validity='pending_full_primary_audit',cases=results,all_owned_native_groups_closed=True,source_namespaces_unchanged=True,full_primary_audit_complete=False,scientific_verdict=None))
    except BaseException as error:
        write(metadata/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None))
        raise
    finally:
        monitor_stop.set()
        if thread is not None:
            thread.join(timeout=15)
        closed=all(inspect(p)['all_processes_closed']for p in children if(p/'request.json').is_file())
        if volume_lease is not None and closed:
            volume_registry.release(volume_lease['token'],note='Closed native children; stopped matrix retained for analysis')
        if lease is not None and closed:
            registry.release(lease['token'],note='All finite native children closed; primary analysis remains separate')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: linux_cold_mode_matrix.py CONTROLS')
    run(sys.argv[1])
