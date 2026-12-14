"""Idle288 handoff: original216, targeted13, frozen1+10, then original poller."""
import ast, ctypes, hashlib, importlib.util, io, json, os, shutil, socket, subprocess, sys, time, traceback, unittest, uuid
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'native-sequence300-source-02'
QUAL = C / 'native-sequence300-qualification-02'
OUT = C / 'native-sequence300-owner-02'
HANDOFF = C / 'native-sequence300-handoff-02'
HANDOFF_OWNER = C / 'native-sequence300-handoff-owner-02'
OLD = C / 'native-sequence288-owner-01/result.json'
OLD_ENTRY = C / 'native-sequence288-source-01/run-native-sequence-288.py'
ORIGINAL_RESERVED = C / 'shared216278-native-owner-01/result.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
LAUNCH = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-sequence-v3/launch.json'
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(BASE))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows, exited_process_times
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory


def read(path):
    for attempt in range(50):
        try:
            path = Path(path); size = path.stat().st_size
            assert size <= 1024**2
            if not size: raise json.JSONDecodeError('incomplete write', '', 0)
            return json.loads(path.read_bytes())
        except (json.JSONDecodeError, FileNotFoundError):
            if attempt == 49: raise
            time.sleep(.02)


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    path = Path(path); raw = (json.dumps(value, indent=2) + '\n').encode()
    assert len(raw) <= 1024**2
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    with temp.open('xb') as stream: stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    deadline=time.monotonic()+5
    while True:
        try:os.replace(temp,path);break
        except PermissionError as error:
            if getattr(error,'winerror',None) not in (5,32,33) or time.monotonic()>=deadline:raise
            time.sleep(.05)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module; spec.loader.exec_module(module); return module


def contexts(*, qualification_required=True):
    manifest = read(OWN / 'source.json')
    assert record(__file__) == manifest['entry_record']
    assert git(CACHE, 'show', manifest['root_commit'] + ':' + manifest['workspace_path']) == Path(__file__).read_bytes()
    if qualification_required:
        q, qo = read(QUAL / 'result.json'), read(C / 'native-sequence300-qualification-owner-02/result.json')
        assert q['finished'] and q['complete'] and q['source_tests'] == dict(tests_run=18, failures=0, errors=0, skipped=0)
        assert qo['finished'] and qo['complete'] and natural(qo['owned_job']) and qo['verification'] == dict(path=str(QUAL / 'result.json'), **record(QUAL / 'result.json'))
        assert q['producer_root'] == manifest['root_commit'] and q['both_runtime_admissions_verified']
    for name in manifest['files']:
        assert git(CACHE, 'show', manifest['root_commit'] + ':' + name) == (QUAL / 'tools' / Path(name).name).read_bytes()
    config = read(OWN / 'launch.json')
    assert git(CACHE / 'Bin', 'show', manifest['bin_commit'] + ':' + LAUNCH) == (OWN / 'launch.json').read_bytes()
    sys.path.insert(0,str(QUAL/'tools'))
    guard = load('native_sequence_control_guard', QUAL / 'tools/native_sequence_control_guard.py'); guard.launch(config)
    original = load('sequence_original288_metadata', OLD_ENTRY)
    _, old_config, _, legacy, node, maps = original.contexts()
    assert config['capacity_policy'] == old_config['capacity_policy']
    assert config['stages']==old_config['stages'] and config['targeted_protocol']==old_config['targeted_protocol']
    pipeline_context(config)
    return manifest, config, guard, legacy, node, maps


def pipeline_context(config):
    binding=config['control_pipeline'];path=D/'Reviews/frozen-control301-source-01/source/Scripts/StructTrain/AxoneTimeLearner/frozen_m4_control_pipeline.py'
    assert git(CACHE,'show',binding['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/frozen_m4_control_pipeline.py')==path.read_bytes()
    module=load('sequence300_pipeline',path)
    proof_path=D/'Reviews/frozen-control301-source-01/verification.json'
    proof,owner=read(proof_path),read(C/'frozen-control301-source-owner-01/result.json')
    assert proof['finished'] and proof['complete'] and proof['pipeline_source_accepted'] and proof['producer_root']==binding['root_commit']
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and owner['verification']==dict(path=str(proof_path),**record(proof_path))
    publication=read(C/'frozen-control301-source-01/publication.json')
    assert publication==dict(bin_commit=binding['bin_commit'],workspace_path=binding['workspace_path'],record=binding['record'])
    raw=git(CACHE/'Bin','show',binding['bin_commit']+':'+binding['workspace_path'])
    assert dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==binding['record'] and json.loads(raw)==module.configuration(binding['root_commit'])
    return module


def admit_both_runtimes(config, maps):
    accepted = {}
    for stage in config['stages']:
        actual = maps[stage['id']]
        proof = actual['contract'].admit_runtime(actual['recipe'], actual['sdk'], actual['gate'], data=D,
            runtime=actual['runtime'], cache=actual['cache'], wall_seconds=stage['native_wall_seconds'],
            memory_bytes=stage['native_memory_bytes'], partition='all', case_id=None)
        accepted[stage['id']] = dict(compiled_root=stage['root_commit'], expected_count=stage['expected_count'],
            runtime=str(actual['runtime']), runtime_files=len(proof['runtime_files']), cache=record(actual['cache']),
            gate=record(actual['gate']), protocol=record(actual['protocol']), models_executed=False)
    return accepted


def query(api, pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    fn = kernel.OpenProcess; fn.argtypes = [api.W.DWORD, api.W.BOOL, api.W.DWORD]; fn.restype = api.W.HANDLE
    handle = fn(0x101000, False, pid)
    assert handle
    return handle


def absent(config):
    return all(not (D / role / stage['attempt']).exists() for stage in config['stages'] for role in ('NativeChecks', 'Reviews', 'Seals'))


def handoff_worker():
    HANDOFF.mkdir(exist_ok=False)
    state = dict(kind='axone_native_sequence_idle_handoff', finished=False, complete=False, models_stopped=False,
                 native_repeated=False, original_files_modified=False)
    api = _Windows(); old_handle = native_handle = replacement_handle = None
    try:
        manifest, config, guard, _, node, maps = contexts()
        state['runtime_admissions'] = admit_both_runtimes(config, maps)
        _, _, inputs = node.inspect_stopped_node()
        assert inputs == read(ORIGINAL_RESERVED)['reserved_input_records']
        ready = read(OUT / 'ready.json')
        old_handle, native_handle, replacement_handle = (query(api, pid) for pid in (config['original_waiter_pid'], config['original_195_pid'], ready['pid']))
        old_identity, native_identity = api.identity(old_handle), api.identity(native_handle)
        old_ready=read(OLD.parent/'ready.json')
        assert old_ready['pid']==config['original_waiter_pid'] and old_ready['identity']==old_identity and old_ready['producer_root']==config['old_sequence_producer']
        assert int(old_identity['creation_filetime']) // 10000 - 11644473600000 == config['original_waiter_creation_unix_ms']
        assert os.path.samefile(old_identity['executable'], sys.executable)
        assert api.identity(replacement_handle) == ready['identity'] and api.running(replacement_handle)
        assert api.running(native_handle) and int(native_identity['creation_filetime']) // 10000 - 11644473600000 == config['original_195_creation_unix_ms']
        assert os.path.samefile(native_identity['executable'],D/'Runtime/732244a2-interleaved-foundations-projection-01/Test_PulseLib_StorageComponents.exe')
        original_bytes, original_record = OLD.read_bytes(), record(OLD)
        fence = load('sequence_metadata_fence', QUAL / 'tools/windows_metadata_fence.py')

        def verify_suspended_documents():
            # This callback is called only after the EXACT metadata process is suspended.
            # No worker child is allowed by the reused fence before this callback.
            current, current_ready = read(OLD), read(OUT / 'ready.json')
            replacement = read(OUT / 'result.json')
            assert current_ready == ready and replacement['phase'] == 'awaiting_metadata_handoff'
            assert api.running(replacement_handle) and api.identity(replacement_handle) == ready['identity']
            parent195 = read(C / 'interleaved195270-native-owner-02/result.json')
            probe = dict(pid=config['original_195_pid'], running=api.running(native_handle),
                creation_unix_ms=int(api.identity(native_handle)['creation_filetime']) // 10000 - 11644473600000,
                owner_finished=parent195['finished'])
            checked = guard.handoff(config, current, ready, probe, producer_root=manifest['root_commit'],
                                    no_native_outputs=absent(config), same_waiter_identity=api.identity(old_handle) == old_identity)
            assert OLD.read_bytes() == original_bytes
            return dict(guard=checked, old_owner_record=original_record, ready_record=record(OUT / 'ready.json'),
                        old_reserved_inputs=inputs)

        state['fence'] = fence.fence(config['original_waiter_pid'], old_identity['creation_filetime'], sys.executable,
                                     verify_suspended_documents)
        save(HANDOFF / 'result.json', state)
        assert not api.running(old_handle) and api.running(native_handle) and api.running(replacement_handle)
        assert OLD.read_bytes() == original_bytes and absent(config)
        state.update(complete=True, producer_root=manifest['root_commit'], replacement_ready=ready,
                     original195_kept_running=True, original_waiter_closed=True, old_owner_record=original_record)
    except Exception:
        state['error'] = traceback.format_exc()
    finally:
        if old_handle and not api.running(old_handle):
            state['observed_old_exit_times'] = exited_process_times(api, old_handle)
        for handle in (old_handle, native_handle, replacement_handle):
            if handle: api.close(handle)
        state['finished'] = True; save(HANDOFF / 'result.json', state)
    return 0 if state['complete'] else 1


def seal_worker(stage_id):
    _, config, _, _, _, maps = contexts()
    stage = next(s for s in config['stages'] if s['id'] == stage_id)
    state = dict(kind='axone_native_sequence_seal', finished=False, complete=False, models_executed=False)
    try:
        seal = load('sequence_seal_' + stage_id, maps[stage_id]['sdk'] / 'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=D, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                attempt=D / 'NativeChecks' / stage['attempt'], role='native', seal_id=stage['attempt'],
                maximum_bytes=stage['maximum_primary_bytes'], maximum_files=1000000))
            seal.verify(SimpleNamespace(data_root=D, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                verify_pointer=D / 'Seals' / stage['attempt'] / 'pointer.archive.json',
                maximum_bytes=stage['maximum_primary_bytes'], maximum_files=1000000))
        state['complete'] = True
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(Path.cwd() / 'verification.json', state)
    return 0 if state['complete'] else 1


def controller():
    manifest, config, guard, legacy, node, maps = contexts()
    envelope_proof=verify_controller_envelope(config)
    assert not OUT.exists(); OUT.mkdir()
    api = _Windows(); self_handle = query(api, os.getpid())
    ready = dict(kind='axone_native_sequence_ready', producer_root=manifest['root_commit'], pid=os.getpid(),
        identity=api.identity(self_handle), source_admission_verified=True, models_executed=False, awaiting_metadata_handoff=True,
        control_pipeline_root=config['control_pipeline']['root_commit'],controller_envelope=envelope_proof)
    api.close(self_handle)
    state = dict(kind='axone_reserved_native_sequence_owner', finished=False, complete=False, models_executed=False,
                 producer_root=manifest['root_commit'], phase='awaiting_metadata_handoff', stages={}, full_P8_accepted=False)
    save(OUT / 'result.json', state); save(OUT / 'ready.json', ready)
    reservation = native_lock = None

    def update(): save(OUT / 'result.json', state)
    def stage_update(key, values): state['stages'].setdefault(key, {}).update(values); update()

    def run_stage(stage):
        key, actual = stage['id'], maps[stage['id']]
        reservation.check(scheduler=True)
        actual['contract'].admit_runtime(actual['recipe'], actual['sdk'], actual['gate'], data=D,
            runtime=actual['runtime'], cache=actual['cache'], wall_seconds=stage['native_wall_seconds'],
            memory_bytes=stage['native_memory_bytes'], partition='all', case_id=None)
        assert not (D / 'Locks/native-worker.lock.group-active.json').exists()
        assert memory()['available_physical_bytes'] >= 12 * 1024**3
        assert shutil.disk_usage(D).free >= 64 * 1024**3 + stage['maximum_primary_bytes']
        for role in ('NativeChecks', 'Reviews', 'Seals'): assert not (D / role / stage['attempt']).exists(), 'started_native_never_retried'
        pool = DiskCapacity(Path(config['capacity_policy']['registry_directory']))
        assert pool.directory.is_relative_to(C) and record(pool.directory / 'capability.json') == config['capacity_policy']['capability_record']
        cap = pool.capability
        assert Path(cap['disk_root']).resolve() == D and cap['storage_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154' and cap['volume_serial'] == 'CC129017'
        ticket = pool.reserve(stage['attempt'], key, stage['root_commit'], stage['maximum_primary_bytes'], uuid.uuid4().hex)
        admission = pool.admit(ticket, case_id=key, root_commit=stage['root_commit'], storage_id=cap['storage_id'], minimum_bytes=stage['maximum_primary_bytes'])
        stage_update(key, dict(quantity_reservation=admission, native_attempt_claimed=True, expected_count=stage['expected_count']))
        native = D / 'NativeChecks' / stage['attempt']; stop = None
        args = ['--source-root', str(actual['sdk']), '--runtime', str(actual['runtime']), '--cache', str(actual['cache']),
                '--protocol', str(actual['protocol']), '--data-root', str(D), '--output', str(native),
                '--archive-id', cap['storage_id'], '--expected-root-commit', stage['root_commit'], '--partition', 'all',
                '--wall-seconds', str(stage['native_wall_seconds']), '--memory-bytes', str(stage['native_memory_bytes'])]
        state['phase'] = 'first_real_' + key; state['models_executed'] = None; update()
        with OwnedWorker(python=sys.executable, entry=actual['gate'], arguments=args, output=D / 'Reviews' / stage['attempt'],
                         memory_bytes=10 * 1024**3, maximum_processes=32, maximum_wall_seconds=stage['outer_wall_seconds']) as owned:
            while True:
                try: reservation.check()
                except Exception: stop = 'node_reservation_changed'
                count = total = logs = 0
                for path in native.rglob('*') if native.exists() else []:
                    try:
                        if not path.is_file(): continue
                        size = path.stat().st_size
                    except FileNotFoundError: continue
                    count += 1; total += size
                    if path.suffix == '.log': logs += size
                if total >= stage['maximum_primary_bytes'] - 16 * 1024**2: stop = 'primary_budget'
                elif logs >= 16 * 1024**2: stop = 'log_budget'
                elif count >= 1000000: stop = 'file_budget'
                elif shutil.disk_usage(D).free < 64 * 1024**3: stop = 'free_disk_budget'
                job = owned.cancel() if stop else owned.poll()
                if job is not None: break
                time.sleep(1)
        stage_update(key, dict(native_owned_job=job, stop_reason=stop, all_owned_processes_closed=job['all_processes_closed']))
        assert job['all_processes_closed']
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--seal', key],
                         output=D / 'Reviews' / ('native-sequence300-seal-' + key + '-01'),
                         memory_bytes=3 * 1024**3, maximum_processes=16, maximum_wall_seconds=3600) as owned:
            seal_job = owned.wait()
        stage_update(key, dict(seal_owned_job=seal_job)); assert natural(seal_job)
        pointer_path = D / 'Seals' / stage['attempt'] / 'pointer.archive.json'
        pointer = read(pointer_path)
        settled = pool.commit_closed(read(ticket)['token'], pointer['total_bytes'], pointer)
        success = False; result = {}
        try:
            result = read(native / 'result.json')
            success = natural(job) and stop is None and result['complete'] and result['native_checks_passed'] and result['expected_cases'] == stage['expected_count'] and result['selected_test_id'] is None
        except Exception:
            stage_update(key, dict(native_result_error=traceback.format_exc()))
        stage_update(key, dict(sealed=True, quantity_settled=True, quantity_settlement=settled, native_pointer=record(pointer_path),
            success=bool(success), models_executed=True if result.get('native_checks_passed') is True else None))
        if result.get('native_checks_passed') is True: state['models_executed'] = True; update()

    try:
        deadline = time.monotonic() + config['maximum_wait_seconds']
        while not (HANDOFF_OWNER / 'result.json').exists():
            assert time.monotonic() < deadline; time.sleep(1)
        howner, proof = read(HANDOFF_OWNER / 'result.json'), read(HANDOFF / 'result.json')
        assert howner['finished'] and howner['complete'] and natural(howner['owned_job']) and proof['finished'] and proof['complete']
        assert proof['replacement_ready'] == ready and proof['producer_root'] == manifest['root_commit']
        assert howner['verification'] == dict(path=str(HANDOFF / 'result.json'), **record(HANDOFF / 'result.json'))
        reservation = node.StoppedNodeReservation(); reservation.__enter__()
        assert reservation.inputs == proof['fence']['documents']['old_reserved_inputs']
        state.update(handoff=record(HANDOFF / 'result.json'), node_reservation=reservation.proof, phase='waiting_for_original175_and195_closure'); update()
        while True:
            reservation.check()
            owners = [read(C / name) for name in ('private-peer175266-native-owner-01/result.json', 'interleaved195270-native-owner-02/result.json')]
            if node.native_barriers_closed(owners): break
            assert time.monotonic() < deadline; time.sleep(10)
        while native_lock is None:
            reservation.check(); candidate = exclusive_dispatch(C / 'local-evaluation-admission-worker.lock')
            try: candidate.__enter__(); native_lock = candidate
            except OSError:
                assert time.monotonic() < deadline; time.sleep(1)
        for stage in config['stages']: run_stage(stage)
        assert all(guard.closed_stage(state['stages'][s['id']]) for s in config['stages'])
        reservation.check(scheduler=True)
        state['phase'] = 'both_native_closed_original_poller_resume_pending'; update()
        native_lock.__exit__(None, None, None); native_lock = None
        reservation.__exit__(None, None, None); reservation = None
        pipeline=pipeline_context(config);binding=config['control_pipeline']
        state['control_pipeline_expected_root']=binding['root_commit'];update()
        with OwnedWorker(python=sys.executable,entry=Path(pipeline.__file__),
            arguments=['--sequence-owner',str(OUT/'result.json'),'--expected-sequence-root',manifest['root_commit']],
            output=D/'Reviews/frozen-control298-run-01',memory_bytes=binding['memory_bytes'],
            maximum_processes=binding['maximum_processes'],maximum_wall_seconds=binding['maximum_wall_seconds']) as owned:
            control_job=owned.wait()
        control=read(pipeline.OUT/'result.json')
        state.update(control_pipeline_job=control_job,control_pipeline_result=dict(path=str(pipeline.OUT/'result.json'),**record(pipeline.OUT/'result.json')));update()
        assert guard.resume_admitted(state['stages'],control_job,control),'control_closure_requires_review_before_poller'
        before_claim = record(node.CLAIMS / (node.GROUP + '.json'))
        script = legacy.SOURCE / 'Scripts/StructTrain/AxoneTimeLearner/Operations/node-reservation-278/register-resumed-poller278.ps1'
        done = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script)], capture_output=True, creationflags=0x08000000)
        (OUT / 'resume.stdout.log').write_bytes(done.stdout); (OUT / 'resume.stderr.log').write_bytes(done.stderr)
        assert done.returncode == 0
        resumed = json.loads(done.stdout.decode('utf-8-sig'))
        assert resumed['source_unchanged'] and resumed['source_commit'] == node.QUEUE
        p = C / 'peer-main-queue236-node-n15-02/result.json'; until = time.monotonic() + 120
        while not p.exists(): assert time.monotonic() < until; time.sleep(1)
        poller = read(p)
        assert poller['kind'] == 'axone_peer_main_queue_node' and poller['queue_source_commit'] == node.QUEUE and poller['execution_node'] == 'AQUA3060'
        assert all(row['group_name'] != node.GROUP for row in poller['groups']) and record(node.CLAIMS / (node.GROUP + '.json')) == before_claim
        state.update(poller_resume=dict(task=resumed, initial_poller_result=record(p), old_g06_claim_unchanged=True, old_g06_not_replayed=True),
                     poller_restarted=True, phase='both_native_closed_original_poller_resumed',
                     complete=all(state['stages'][s['id']]['success'] for s in config['stages']) and natural(control_job) and control['complete'])
    except Exception: state['error'] = traceback.format_exc()
    finally:
        if native_lock is not None: native_lock.__exit__(None, None, None)
        if reservation is not None: reservation.__exit__(None, None, None)
        state['finished'] = True; update()
    return 0 if state['complete'] else 1


def qualify_worker():
    QUAL.mkdir(exist_ok=False); state = dict(kind='axone_native_sequence_source_qualification', finished=False, complete=False, models_executed=False)
    try:
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before={name:source_closure(BASE.parent/name) for name in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        manifest = read(OWN / 'source.json')
        for pkg in manifest['packs']:
            p = C / pkg['name']; assert record(p) == {k: pkg[k] for k in ('bytes', 'sha256')}
            with p.open('rb') as stream:
                done = subprocess.run([str(GIT), '-C', str(CACHE / pkg['repository_path']), 'index-pack', '--stdin'], stdin=stream, capture_output=True, creationflags=0x08000000)
            assert done.returncode == 0
        assert git(CACHE, 'show', manifest['root_commit'] + ':' + manifest['workspace_path']) == Path(__file__).read_bytes()
        assert git(CACHE / 'Bin', 'show', manifest['bin_commit'] + ':' + LAUNCH) == (OWN / 'launch.json').read_bytes()
        tools = QUAL / 'tools'; tools.mkdir(); rows = []
        for name in manifest['files']:
            raw = git(CACHE, 'show', manifest['root_commit'] + ':' + name); p = tools / Path(name).name; p.write_bytes(raw)
            if p.suffix == '.py': ast.parse(raw)
            else:
                cmd = "$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseFile('" + str(p) + "',[ref]$t,[ref]$e);if($e.Count){exit 1}"
                assert subprocess.run(['powershell.exe', '-NoProfile', '-Command', cmd], creationflags=0x08000000).returncode == 0
            rows.append(dict(name=p.name, workspace_path=name, **record(p)))
        sys.path.insert(0, str(tools)); guard = load('native_sequence_guard', tools / 'native_sequence_guard.py')
        guard = load('native_sequence_control_guard',tools/'native_sequence_control_guard.py')
        config = read(OWN / 'launch.json'); guard.launch(config)
        previous_path=C/'native-sequence300-qualification-01/result.json'
        previous,previous_owner=read(previous_path),read(C/'native-sequence300-qualification-owner-01/result.json')
        assert previous['finished'] and previous['complete'] and previous['producer_root']=='fbe76d1b068ad06fdecc953387766de831917e1b'
        assert previous['source_tests']==dict(tests_run=18,failures=0,errors=0,skipped=0)
        assert previous_owner['finished'] and previous_owner['complete'] and natural(previous_owner['owned_job']) and previous_owner['verification']==dict(path=str(previous_path),**record(previous_path))
        previous_tools=C/'native-sequence300-qualification-01/tools'
        assert (tools/'test_native_sequence_control_guard.py').read_bytes()==(previous_tools/'test_native_sequence_control_guard.py').read_bytes()
        before_guard=ast.parse((previous_tools/'native_sequence_control_guard.py').read_bytes())
        after_guard=ast.parse((tools/'native_sequence_control_guard.py').read_bytes())
        def functions(tree):return {n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
        assert functions(before_guard)==functions(after_guard)
        first_driver=Path(C/'native-sequence300-source-01/run-native-sequence-300.py')
        first_tree=ast.parse(first_driver.read_bytes())
        current_normalized=Path(__file__).read_text().replace('native-sequence300-controller-job-02','native-sequence300-controller-job-01').replace('file_record(Path(__file__))','dict(path=str(Path(__file__).resolve()),**record(__file__))')
        checked_tree=ast.parse(current_normalized)
        for name in ('save','controller','verify_controller_envelope'):
            assert functions(first_tree)[name]==functions(checked_tree)[name]
        schema_path=D/'Reviews/frozen-control301-source-01/verification.json';schema=read(schema_path)
        assert schema['finished'] and schema['complete'] and schema['actual_envelope']['actual_sdk_request_accepted'] and schema['old_bytes_schema_rejected']
        failure_path=C/'native-sequence300-controller-owner-01/result.json';failure=read(failure_path)
        assert failure['finished'] and not failure['complete'] and failure['owned_job']['all_processes_closed'] and not failure['owned_job']['descendants_terminated']
        assert not (C/'native-sequence300-owner-01').exists() and not HANDOFF.exists()
        state['source_tests']=previous['source_tests'];state['source_tests_repeated']=False
        state['retained18_origin']=dict(path=str(previous_path),**record(previous_path))
        state['real_sdk_request_schema_acceptance']=dict(path=str(schema_path),**record(schema_path))
        state['first_controller_failure']=dict(path=str(failure_path),**record(failure_path))
        _, config, _, _, node, maps = contexts(qualification_required=False)
        state['runtime_admissions'] = admit_both_runtimes(config, maps)
        _, node_proof, inputs = node.inspect_stopped_node()
        assert inputs == read(ORIGINAL_RESERVED)['reserved_input_records'] and absent(config)
        state['control_pipeline_preflight']=pipeline_context(config).preflight()[0]
        original=load('source300_original288',OLD_ENTRY)
        current_tree=ast.parse(Path(__file__).read_text().replace('native-sequence300','native-sequence288'))
        previous_tree=ast.parse(Path(original.__file__).read_bytes())
        def find(tree,name):return next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name)
        for name in ('run_stage','seal_worker','admit_both_runtimes','absent','query'):
            assert ast.dump(find(current_tree,name),include_attributes=False)==ast.dump(find(previous_tree,name),include_attributes=False)
        state['original_physical_stage_and_seal_functions_unchanged']=True
        api = _Windows()
        for pid, milliseconds in ((config['original_waiter_pid'], config['original_waiter_creation_unix_ms']),
                                  (config['original_195_pid'], config['original_195_creation_unix_ms'])):
            handle = query(api, pid)
            try:
                assert api.running(handle) and int(api.identity(handle)['creation_filetime']) // 10000 - 11644473600000 == milliseconds
            finally: api.close(handle)
        original_fence = git(CACHE, 'show', 'a1c7f334dd4be6fee362df03b0bbbb918c0fb02a:Scripts/StructTrain/AxoneTimeLearner/windows_metadata_fence.py')
        assert (tools / 'windows_metadata_fence.py').read_bytes() == original_fence
        assert before=={name:source_closure(BASE.parent/name) for name in before}
        state.update(complete=True, producer_root=manifest['root_commit'], source_records=rows, existing_fence_unchanged=True,
                     original_node_proof=node_proof, both_runtime_admissions_verified=True, original_waiter_and195_live=True,
                     no_native_outputs=True, processes_suspended_or_stopped=False)
        state['all_five_sdks_unchanged']=True
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(QUAL / 'result.json', state)
    return 0 if state['complete'] else 1


def verify_controller_envelope(config):
    output=D/'Reviews/native-sequence300-controller-job-02';assert Path.cwd().resolve()==output
    request,identity=read(output/'request.json'),read(output/'owned-process.json')
    wanted=config['controller_envelope'];assert all(request[k]==v for k,v in wanted.items())
    assert request['entry']==file_record(Path(__file__)) and request['arguments']==['--controller-worker']
    api=_Windows();handle=query(api,os.getpid());job=None
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenJobObjectW
    opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];opening.restype=api.W.HANDLE
    try:
        assert identity['pid']==os.getpid() and api.identity(handle)=={k:identity[k] for k in ('executable','creation_filetime')}
        job=opening(4,False,identity['job_name']);api.check(job);belongs=api.W.BOOL()
        api.check(api.in_job(handle,job,ctypes.byref(belongs)));assert bool(belongs.value)
        limits=api.limits(job)
        assert {k:limits[k] for k in ('flags','memory_bytes','maximum_processes')}==dict(flags=8712,memory_bytes=32*1024**3,maximum_processes=64)
        return dict(actual_kernel_limits=limits,job_name=identity['job_name'],pid=os.getpid(),verified=True)
    finally:
        if job:api.close(job)
        api.close(handle)


def controller_envelope():
    manifest,config,_,_,_,_=contexts();owner=C/'native-sequence300-controller-owner-02';owner.mkdir(exist_ok=False)
    state=dict(kind='axone_bounded_native_sequence_owner',finished=False,complete=False,producer_root=manifest['root_commit'])
    save(owner/'result.json',state)
    try:
        limits=config['controller_envelope']
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--controller-worker'],
            output=D/'Reviews/native-sequence300-controller-job-02',**limits) as owned:
            state['owned_process']=read(D/'Reviews/native-sequence300-controller-job-02/owned-process.json');save(owner/'result.json',state)
            job=owned.wait()
        state['owned_job']=job;state['complete']=natural(job) and read(OUT/'result.json')['complete'] is True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(owner/'result.json',state)
    return 0 if state['complete'] else 1


def envelope(mode):
    manifest = read(OWN / 'source.json'); assert record(__file__) == manifest['entry_record']
    if mode == 'qualify':
        owner = C / 'native-sequence300-qualification-owner-02'; args = ['--qualify-worker']; output = D / 'Reviews/native-sequence300-qualification-02'
        limit, memory_bytes, seconds = 16, 2 * 1024**3, 1800
    else:
        owner = HANDOFF_OWNER; args = ['--handoff-worker']; output = D / 'Reviews/native-sequence300-handoff-02'
        limit, memory_bytes, seconds = 16, 2 * 1024**3, 900
    owner.mkdir(exist_ok=False); state = dict(kind='axone_native_sequence_' + mode + '_owner', finished=False, complete=False, models_executed=False)
    save(owner / 'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=args, output=output,
                         memory_bytes=memory_bytes, maximum_processes=limit, maximum_wall_seconds=seconds) as owned: job = owned.wait()
        state['owned_job'] = job; path = QUAL / 'result.json' if mode == 'qualify' else HANDOFF / 'result.json'
        proof = read(path); state['verification'] = dict(path=str(path), **record(path))
        assert natural(job) and proof['finished'] and proof['complete']; state['complete'] = True
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(owner / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--qualify-worker']: result = qualify_worker()
    elif args == ['--handoff-worker']: result = handoff_worker()
    elif args == ['--handoff']: result = envelope('handoff')
    elif args == ['--controller-worker']: result = controller()
    elif args == ['--controller']: result = controller_envelope()
    elif len(args) == 2 and args[0] == '--seal': result = seal_worker(args[1])
    else: assert not args; result = envelope('qualify')
    raise SystemExit(result)
