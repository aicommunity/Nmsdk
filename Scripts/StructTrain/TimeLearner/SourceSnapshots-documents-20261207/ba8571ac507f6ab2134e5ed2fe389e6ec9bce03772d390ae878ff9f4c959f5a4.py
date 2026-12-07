"""Read explicitly retained cold Train cases; never launch a simulator.

Each large audit runs in a fresh Python process under one bounded Windows Job.
Source execution, evidence validity and scientific quality remain separate.
"""
from pathlib import Path
import argparse
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError(reason)


def context(request):
    request = Path(request).resolve(strict=True)
    q = load(request)
    base, actor, output = (Path(q[k]) for k in ('worker_root', 'actor', 'output_root'))
    require(os.name == 'nt' and q['kind'] == 'timelearner_windows_closed_native_train_audit'
            and q['schema_version'] == 1 and request.parent == base/'controls'/q['job_id']
            and output == base/'jobs'/q['job_id'], 'closed_train_audit_scope')
    require(base.resolve(strict=True) == base and actor.resolve(strict=True) == actor
            and actor.is_relative_to(base), 'closed_train_audit_source_scope')
    require(re.fullmatch(r'[a-z][a-z0-9-]{1,89}', q['job_id'])
            and 1 <= len(q['cases']) <= 16
            and all(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,80}', c['id']) for c in q['cases'])
            and 2*1024**3 <= q['memory_bytes'] <= 24*1024**3
            and q['other_reserved_memory_bytes'] >= 0
            and q['minimum_free_bytes'] >= 32*1024**3
            and 0 < q['maximum_output_bytes'] <= 4*1024**3
            and 0 < q['maximum_case_wall_seconds'] <= q['maximum_wall_seconds'] <= 86400,
            'closed_train_audit_declaration_limits')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    require(file_record(Path(__file__))['sha256'] == q['worker_sha256'], 'closed_train_audit_worker_changed')
    return q, request.parent, base, actor, output


def audit_case(request, identity):
    q, controls, base, actor, output = context(request)
    directory = output/identity
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution

    def write(name, value):
        return write_json_record(directory/name, value, output_root=output)['file']

    try:
        case = next(c for c in q['cases'] if c['id'] == identity)
        native = Path(case['native']).resolve(strict=True)
        require(native.is_relative_to(base/'jobs') and not native.is_relative_to(output), 'closed_train_audit_native_scope')
        for key in ('job', 'execution', 'process'):
            require(file_record(Path(case[key]['path'])) == case[key], 'closed_train_audit_original_changed:'+key)
        job, execution, process = (load(case[key]['path']) for key in ('job', 'execution', 'process'))
        require(process['execution'] == 'completed' and process['all_processes_closed']
                and process['runtime_provenance'] == 'loaded_files_captured', 'closed_train_audit_source_not_closed')
        require(execution['training_outcome'] == case['training_outcome'], 'closed_train_audit_outcome_changed')
        audited = audit_execution('train', native, job)
        require(audited['training_outcome'] == execution['training_outcome'], 'closed_train_audit_outcome_disagrees')
        full_audit = write('full-primary-audit.json', audited)
        for key in ('job', 'execution', 'process'):
            require(file_record(Path(case[key]['path'])) == case[key], 'closed_train_audit_original_changed_after:'+key)
        write('result.json', dict(execution='completed', validity='valid', full_primary_audit=full_audit,
            original_training_outcome=execution['training_outcome'], original_Native_execution=process['execution'],
            completed_boundary=execution['completed_boundary'], original_model_revision=execution['model_revision'],
            model_imported_for_Test=False, new_Native_calls=0, scientific_verdict=None))
        return 0
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
            no_automatic_Train_retry=True, new_Native_calls=0))
        return 1


def run(request):
    q, controls, base, actor, output = context(request)
    require(not output.exists() and len({c['id'] for c in q['cases']}) == len(q['cases']),
            'closed_train_audit_fresh_output_and_unique_cases')
    output.mkdir()
    log = (output/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel

    def write(name, value):
        return write_json_record(output/name, value, output_root=output)['file']

    begun = time.monotonic()
    child = None
    try:
        api, kernel = _kernel()
        whole = api.create_job(None, 'Local\\TimeLearner-ClosedTrainAudit-'+q['job_id'])
        api.check(whole)
        limits = api.Limits()
        limits.basic.flags = 0x2000 | 0x200 | 0x8 | 0x20
        limits.basic.processes = 32
        limits.basic.priority = 0x4000
        limits.job_memory = q['memory_bytes']
        api.check(api.set_job(whole, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        api.check(api.assign(whole, kernel.GetCurrentProcess()))
        memory = api.Memory()
        memory.length = ctypes.sizeof(memory)
        api.check(api.memory_status(ctypes.byref(memory)))
        require(memory.available_physical >= q['memory_bytes']+q['other_reserved_memory_bytes']+3*1024**3,
                'closed_train_audit_memory_admission')
        write('owner.json', dict(pid=os.getpid(), **api.identity(kernel.GetCurrentProcess())))
        before = _source_snapshot(actor, q['actor_commit'])

        def guard():
            require(time.monotonic()-begun < q['maximum_wall_seconds']
                    and not (controls/'cancel.request').exists(), 'closed_train_audit_timeout_or_cancel')
            require(shutil.disk_usage(base).free >= q['minimum_free_bytes'], 'closed_train_audit_disk_floor')
            require(sum(p.stat().st_size for p in output.rglob('*') if p.is_file()) <= q['maximum_output_bytes'],
                    'closed_train_audit_output_budget')

        rows = []
        for case in q['cases']:
            guard()
            directory = output/case['id']
            directory.mkdir()
            write(case['id']+'-started.json', dict(id=case['id'], source=case['execution'], new_Native_calls=0))
            started = time.monotonic()
            with (directory/'stdout.log').open('xb') as stdout, (directory/'stderr.log').open('xb') as stderr:
                child = subprocess.Popen([sys.executable, '-B', str(Path(__file__)), str(request), '--case', case['id']],
                    cwd=base, stdout=stdout, stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW)
                write(case['id']+'-owner.json', dict(pid=child.pid, executable=sys.executable,
                    command_kind='read_only_python_audit', new_Native_calls=0))
                while child.poll() is None:
                    guard()
                    require(time.monotonic()-started < q['maximum_case_wall_seconds'], 'closed_train_case_timeout')
                    time.sleep(2)
                code = child.wait()
                child = None
            result = directory/'result.json'
            rows.append(dict(id=case['id'], returncode=code, wall_seconds=time.monotonic()-started,
                audit_result=file_record(result) if result.exists() else None,
                failure=file_record(directory/'failure.json') if (directory/'failure.json').exists() else None,
                kernel_job_limits=api.limits(whole)))
            write(case['id']+'-closed.json', rows[-1])
        require(_source_snapshot(actor, q['actor_commit']) == before, 'closed_train_audit_actor_changed')
        write('terminal.json', dict(controller_execution='completed', cases=rows,
            all_audits_passed=all(r['returncode'] == 0 and r['audit_result'] for r in rows),
            all_owned_children_closed=True, new_Native_calls=0, new_Train=False, scientific_verdict=None))
    except BaseException as error:
        if child is not None and child.poll() is None:
            child.terminate()
            child.wait(timeout=30)
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
            no_automatic_Train_retry=True, new_Native_calls=0))
        raise


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path, nargs='?', default=Path(__file__).with_name('request.json'))
    parser.add_argument('--case')
    args = parser.parse_args()
    if args.case is not None:
        sys.exit(audit_case(args.request, args.case))
    run(args.request)
