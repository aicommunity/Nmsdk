"""Finite requirement-selected tests of an immutable, already built SDK.

Each leaf gets a private byte-verified runtime copy, Python cgroup and Native
cgroup. The real host lease charges all their maxima. This is implementation
acceptance, not scientific training or an all-modes certificate.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback

from . import gtest_full_names
from .contained_process import inspect, stop
from .contained_runner import execute
from .linux_parallel_frozen_orders import aggregate_memory, execution_waves, verify_closed_limits
from .native_gate import _environment, run_native_gate
from .native_test_environment import ARTIFACT_ENVIRONMENT
from .owned_python_job import _allocated_output_bytes, _source_snapshot
from .resource_reservations import Reservations, coalesce_resource_requests
from .runtime import digest_json, file_record, resolved_libraries, runtime_content_identity, snapshot, source_closure


def load(p): return json.loads(Path(p).read_bytes())
def require(value, reason):
    if not value: raise ValueError(reason)
def write(p, value):
    with Path(p).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, indent=2, allow_nan=False); f.write('\n'); f.flush(); os.fsync(f.fileno())


def runtime_files(root):
    """Physical bytes; file aliases may resolve only within this runtime."""
    root = Path(root).resolve(strict=True)
    rows = {}
    for p in sorted(root.rglob('*')):
        require(p.resolve(strict=True).is_relative_to(root) and not(p.is_dir() and p.is_symlink()),
            'prebuilt_gate_runtime_alias')
        if p.is_file():
            h = hashlib.sha256()
            with p.open('rb') as f:
                for block in iter(lambda: f.read(1024**2), b''): h.update(block)
            rows[p.relative_to(root).as_posix()] = dict(size=p.stat().st_size, sha256=h.hexdigest())
    return rows


def context(request):
    request = Path(request).resolve(strict=True); q = load(request); B = Path(q['base']); C = request.parent
    require(sys.platform == 'linux' and B in (Path('/home/user/Nmsdk-experiments'),
        Path('/media/user/Data/TimeLearnerRefactor')) and
        B.resolve(strict=True) == B and C == B/'requests'/q['job_id'] and
        re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,150}', q['job_id']) and
        q['kind'] == 'timelearner_prebuilt_native_gate_cohort' and type(q['schema_version']) is int and q['schema_version'] == 1,
        'prebuilt_gate_request_scope')
    A = Path(q['actor']); require(A == Path(__file__).resolve().parents[3] and A.is_relative_to(B), 'prebuilt_gate_actor')
    require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'prebuilt_gate_worker_changed')
    require(type(q['groups']) is dict and q['groups'] and all(re.fullmatch(r'[a-z][a-z0-9_-]{0,70}', n) for n in q['groups']),
        'prebuilt_gate_groups')
    names = []
    for group in q['groups'].values():
        gtest_full_names.validate_names(group['expected_test_ids']); names.extend(group['expected_test_ids'])
        if group.get('data_inputs'):
            from .native_gate_inputs import valid_declarations
            require(valid_declarations(group['data_inputs']), 'prebuilt_gate_declared_inputs')
    gtest_full_names.validate_names(names)
    total = aggregate_memory(q['concurrency'], q['controller_memory_bytes'], q['worker_memory_bytes'], q['native_memory_bytes'])
    require(type(q['maximum_output_bytes']) is int and 0 < q['maximum_output_bytes'] <= 16*1024**3 and
        type(q['minimum_free_bytes']) is int and q['minimum_free_bytes'] >=
        (32 if B==Path('/home/user/Nmsdk-experiments') else 8)*1024**3 and
        all(type(q[k]) is int and 1 <= q[k] <= 86400 for k in ('native_wall_seconds', 'maximum_campaign_seconds')),
        'prebuilt_gate_limits')
    return q, B, C, B/'readbacks'/q['job_id'], total


def closed(path):
    return not(path/'request.json').exists() or inspect(path)['all_processes_closed']


def case(request, name):
    q, B, C, O, _ = context(request); P = O/name; runtime = P/'runtime'
    before = runtime_files(runtime)
    spec = load(P/'specification.json')
    require(spec['expected_test_ids'] == q['groups'][name]['expected_test_ids'] and
        spec['source_root'] == q['source_root'] and spec['runtime_manifest'] == str(P/'runtime.json') and
        spec['process_limits']['memory_bytes'] == q['native_memory_bytes'], 'prebuilt_gate_leaf_declaration')
    result = run_native_gate(P/'specification.json', P/'gate')
    require(result['validity'] == 'valid' and result['assertion_status'] in ('passed', 'failed') and
        closed(P/'gate/process/contained'), 'prebuilt_gate_leaf_incomplete')
    require(runtime_files(runtime) == before, 'prebuilt_gate_private_runtime_changed')
    write(P/'terminal.json', dict(execution='completed', assertion_status=result['assertion_status'],
        tests=len(spec['expected_test_ids']), result=file_record(P/'gate/result.json'),
        junit=file_record(P/'gate/native.xml'), private_runtime_unchanged=True, all_native_groups_closed=True))


def run(request):
    q, B, C, O, memory = context(request); require(not O.exists(), 'prebuilt_gate_fresh_output')
    A = Path(q['actor']); S = Path(q['source_root']); original = load(q['runtime']['path'])
    require(file_record(Path(q['runtime']['path'])) == q['runtime'] and
        file_record(Path(q['cmake_cache'])) == q['cmake_cache_record'] and source_closure(S) == original['source_closure'],
        'prebuilt_gate_input_changed')
    if 'additional_fixture_Git' in original:
        require(file_record(Path(original['additional_fixture_source']['path'])) == original['additional_fixture_source'] and
                original['additional_fixture_source']['sha256']==original['additional_fixture_Git']['sha256'],
                'prebuilt_gate_additional_fixture_source_changed')
    group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].lstrip('/')
    require((group/'memory.max').read_text().strip() == str(q['controller_memory_bytes']) and
        (group/'memory.swap.max').read_text().strip() == '0', 'prebuilt_gate_controller_kernel_limit')
    available = int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    require(available >= memory+3*1024**3 and shutil.disk_usage(B).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
        'prebuilt_gate_resource_admission')
    O.mkdir(); write(O/'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
    log = (O/'worker.log').open('x', encoding='utf-8', buffering=1); sys.stdout = log; sys.stderr = log
    pool = Reservations.open_existing(B/'resource-reservations.sqlite3'); lease = None
    source_before = _source_snapshot(A, q['actor_commit']); original_root = Path(original['executable']['path']).parent
    original_before = runtime_files(original_root); cancelled = threading.Event(); lock = threading.Lock(); checked = [0.]
    started = time.monotonic(); results = []
    def guard(_=None):
        require(not cancelled.is_set() and not(C/'cancel.request').exists(), 'prebuilt_gate_cancelled')
        with lock:
            if time.monotonic()-checked[0] < 2: return
            checked[0] = time.monotonic()
            require(time.monotonic()-started < q['maximum_campaign_seconds'] and
                shutil.disk_usage(B).free >= q['minimum_free_bytes'] and _allocated_output_bytes(O) <= q['maximum_output_bytes'],
                'prebuilt_gate_campaign_bound')
            pool.heartbeat(lease['token'], ttl_seconds=1200)
    try:
        resources = [dict(path=str(p), access=a) for p, a in
            ((A, 'read'), (S, 'read'), (C, 'read'), (original_root, 'read'),
             (Path(q['runtime']['path']).parent, 'read'), (Path(q['cmake_cache']).parent, 'read'), (O, 'write'))]
        resources.extend(dict(path=str(Path(row['path']).parent),access='read')
                         for group in q['groups'].values() for row in group.get('data_inputs',[]))
        lease = pool.reserve(q['job_id'], coalesce_resource_requests(resources),
            demands=dict(slots=1, memory_bytes=memory, disk_bytes=q['maximum_output_bytes']), ttl_seconds=1200)
        write(O/'reservation.json', lease)
        for name, row in q['groups'].items():
            guard(); P = O/name; P.mkdir(); rt = P/'runtime'; shutil.copytree(original_root, rt, symlinks=False)
            require(runtime_files(rt) == original_before, 'prebuilt_gate_copy_bytes_changed')
            search = sorted({str(p.parent) for p in rt.rglob('*.so*') if p.is_file()})
            environment = dict(original['loader_environment'], LD_LIBRARY_PATH=':'.join([*search, str(rt)]))
            with _environment(environment):
                manifest = snapshot(S, rt/Path(original['executable']['path']).name,
                    rt/Path(original['app_ini']['path']).name, Path(q['cmake_cache']))
            for key in ('additional_fixture_Git','additional_fixture_source','fixture_link_mode','replaced_fixture_Git'):
                if key in original:
                    manifest[key]=original[key]
            require(manifest['executable']['sha256'] == original['executable']['sha256'] and
                manifest['app_ini']['sha256'] == original['app_ini']['sha256'], 'prebuilt_gate_runtime_bytes_changed')
            for library in manifest['resolved_libraries']:
                if Path(library['path']).name.startswith(('libNmsdk', 'libRdk', 'librdk')):
                    require(Path(library['path']).is_relative_to(rt), 'prebuilt_gate_project_library_outside_copy')
            write(P/'runtime.json', manifest)
            spec = dict(kind='timelearner_native_test_gate', schema_version=6, runtime_manifest=str(P/'runtime.json'),
                source_root=str(S), expected_test_ids=row['expected_test_ids'], maximum_wall_seconds=q['native_wall_seconds'],
                asan_options='', cooperative_runtime_capture=True,
                process_limits=dict(memory_bytes=q['native_memory_bytes'], tasks=64), data_inputs=row.get('data_inputs',[]),
                artifact_directories={key:'artifact-'+str(i) for i, key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
            write(P/'specification.json', spec)
        py = dict(schema_version=2, source_closure=dict(kind='timelearner_prebuilt_gate_controller', actor=q['actor_commit']),
            executable=file_record(Path(sys.executable)), app_ini=file_record(Path(request)), compiler=file_record(Path(sys.executable)),
            resolved_libraries=resolved_libraries(Path(sys.executable)), loaded_process_files=None,
            loader_environment={k:os.environ[k] for k in ('LD_LIBRARY_PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM') if k in os.environ},
            build_flags=dict(role='Python test coordinator; no compiled-neural-runtime claim'))
        py['runtime_identity'] = runtime_content_identity(py); py['runtime_fingerprint'] = digest_json(py['runtime_identity'])
        def leaf(name):
            P = O/name
            try:
                outcome = execute(py, ['-B', str(C/'worker.py'), str(request), '--case', name], A, P/'controller',
                    q['native_wall_seconds']+1800, memory_bytes=q['worker_memory_bytes'], tasks=128, monitor=guard)
                require(outcome['execution'] == 'completed' and closed(P/'controller/contained') and
                    (P/'terminal.json').is_file(), 'prebuilt_gate_python_leaf_incomplete:'+name)
                for path, limit in ((P/'controller/contained', q['worker_memory_bytes']),
                                    (P/'gate/process/contained', q['native_memory_bytes'])):
                    verify_closed_limits(path, inspect(path), limit)
                return dict(group=name, **load(P/'terminal.json'))
            except BaseException:
                cancelled.set(); raise
        for width, names in execution_waves(list(q['groups']), q['concurrency']):
            with ThreadPoolExecutor(width) as executor:
                for future in as_completed([executor.submit(leaf, name) for name in names]):
                    results.append(future.result()); guard()
                    write(O/'progress.pending.json', dict(completed_groups=len(results), declared_groups=len(q['groups']),
                        completed_tests=sum(r['tests'] for r in results), parallel_limit=width))
                    os.replace(O/'progress.pending.json', O/'progress.json')
        require(runtime_files(original_root) == original_before and source_closure(S) == original['source_closure'] and
            _source_snapshot(A, q['actor_commit']) == source_before and file_record(Path(q['runtime']['path'])) == q['runtime'] and
            file_record(Path(q['cmake_cache'])) == q['cmake_cache_record'],
            'prebuilt_gate_original_inputs_changed')
        write(O/'terminal.json', dict(execution='completed', validity='valid', groups=results,
            tests=sum(r['tests'] for r in results), assertion_status='passed' if all(r['assertion_status']=='passed' for r in results) else 'failed',
            original_runtime_and_sources_unchanged=True, aggregate_memory_bytes=memory,
            all_python_and_native_groups_closed=True, scientific_training_result=False, full_plan_matrix_accepted=False))
    except BaseException as e:
        cancelled.set(); write(O/'failure.json', dict(reason=repr(e), traceback=traceback.format_exc(), completed_groups=results)); raise
    finally:
        for name in q['groups']:
            for p in (O/name/'controller/contained', O/name/'gate/process/contained'):
                if not closed(p): stop(p)
        if lease is not None and all(closed(O/name/p) for name in q['groups'] for p in ('controller/contained', 'gate/process/contained')):
            pool.release(lease['token'], note='All declared test Python and Native groups closed; files retained.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('request', type=Path); parser.add_argument('--case')
    args = parser.parse_args(argv)
    return case(args.request, args.case) if args.case else run(args.request)


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    main()
