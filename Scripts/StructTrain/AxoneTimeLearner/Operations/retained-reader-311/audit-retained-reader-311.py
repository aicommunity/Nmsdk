"""Read retained g10/103 metadata and present kernel objects; never rerun a reader."""
import ast
import ctypes
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'retained-reader311-source-01'
OWNER = C / 'retained-reader311-owner-01'
OUT = D / 'Reviews/retained-reader311-audit-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
ATTEMPT = 'peer-main-b80d969b-103-01'
ANALYSIS = ATTEMPT + '-analysis-queue250-01'
CASE = 'axone_span200_c25pf_rs_hetero_s09_b2048'
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()
    assert len(raw) <= 1024**2
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def kernel_observation(job, process):
    """The present object state cannot establish historical natural closure."""
    api = _Windows()
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    open_job = kernel.OpenJobObjectW
    open_job.restype = api.W.HANDLE
    open_job.argtypes = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR]
    open_process = kernel.OpenProcess
    open_process.restype = api.W.HANDLE
    open_process.argtypes = [api.W.DWORD, api.W.BOOL, api.W.DWORD]
    result = dict(original_job_name=job['job_name'], original_pid=process['pid'],
                  original_creation_filetime=process['creation_filetime'], historical_natural_closure_proven=False)
    ctypes.set_last_error(0)
    handle = open_job(4, False, job['job_name'])
    if handle:
        try:
            result['job_object_present_now'] = True
            try:
                result['current_job_pids'] = api.pids(handle)
                result['current_limits'] = api.limits(handle)
            except Exception as error:
                result['current_job_observation_error'] = str(error)
        finally:
            api.close(handle)
    else:
        result['open_job_winerror'] = ctypes.get_last_error()
        result['job_object_present_now'] = False if result['open_job_winerror'] == 2 else None
    ctypes.set_last_error(0)
    handle = open_process(0x1000, False, process['pid'])
    if handle:
        try:
            try:
                identity = api.identity(handle)
                result['current_pid_identity'] = identity
                result['original_process_present_now'] = identity['creation_filetime'] == process['creation_filetime']
            except OSError as error:
                result['current_pid_observation_error'] = str(error)
                result['original_process_present_now'] = None
        finally:
            api.close(handle)
    else:
        result['open_process_winerror'] = ctypes.get_last_error()
        result['original_process_present_now'] = False if result['open_process_winerror'] == 87 else None
    return result


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_reader311_metadata_audit', finished=False, complete=False,
                 models_executed=False, reader_repeated=False, training_repeated=False,
                 native_repeated=False, old_worker_reclassified=False, full_P6_accepted=False)
    try:
        own = small(OWN / 'source.json')
        assert record(__file__) == own['entry_record']
        for package in own['packs']:
            path = C / package['name']
            assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
            with path.open('rb') as stream:
                done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'],
                                      stdin=stream, capture_output=True, creationflags=0x08000000)
            assert done.returncode == 0
        raw = subprocess.check_output([str(GIT), '-C', str(CACHE), 'show',
            own['root_commit'] + ':' + own['workspace_path']], creationflags=0x08000000)
        assert raw == Path(__file__).read_bytes()
        ast.parse(raw)
        before = source_closure(SDK)
        files = {'finalizer': C / 'peer-main-queue299-g10-finalizer-01/result.json',
                 'analysis': D / 'Experiments' / ANALYSIS / 'result.json',
                 'analysis_pointer': D / 'Seals' / ANALYSIS / 'pointer.archive.json',
                 'native_pointer': D / 'Seals' / ATTEMPT / 'pointer.archive.json'}
        for name in ('result.json', 'owned-process.json', 'request.json', 'limits-before-exec.json'):
            files['reader_' + name] = D / 'Reviews' / (ANALYSIS + '-job') / name
        values = {name: small(path) for name, path in files.items()}
        original = {name: dict(path=str(path), **record(path)) for name, path in files.items()}
        group = values['finalizer']
        assert group['finished'] is True and group['complete'] is False
        assert group['all_owned_native_jobs_closed'] is True and len(group['cases']) == 10
        rows = [row for row in group['cases'] if row['case_id'] == CASE]
        assert len(rows) == 1 and rows[0]['attempt_id'] == ATTEMPT
        row = rows[0]
        assert row['native_accounted'] is True and row['native_checks_passed'] is True
        assert row['transport_audit_complete'] is True and row['reader_complete'] is False
        assert sum(item['reader_complete'] is True for item in group['cases']) == 9
        assert row['native_pointer']['archive_relative'] == files['native_pointer'].relative_to(D).as_posix()
        assert record(files['native_pointer']) == {key: row['native_pointer'][key] for key in ('bytes', 'sha256')}
        job = values['reader_result.json']
        process = values['reader_owned-process.json']
        assert job == row['reader_owned_job'] and job['returncode'] == 0
        assert job['all_processes_closed'] is False and job['validity'] == 'invalid_or_incomplete'
        assert job['reason'] == 'incomplete_windows_job_membership'
        assert process['job_name'] == job['job_name']
        assert process['creation_filetime'] == job['process_times']['creation_filetime']
        analysis = values['analysis']
        assert analysis['analysis_complete'] is True and analysis['native_execution_verified'] is True
        assert analysis['case_id'] == CASE and analysis['native_manifest_sha256'] == values['native_pointer']['manifest']['sha256']
        assert analysis['actual_windows'] == 317 and analysis['actual_samples'] == 9510317
        state['present_kernel_objects'] = kernel_observation(job, process)
        assert source_closure(SDK) == before
        assert original == {name: dict(path=str(path), **record(path)) for name, path in files.items()}
        state.update(complete=True, producer_root=own['root_commit'], immutable_inputs=original,
                     source_unchanged=True, case_id=CASE, original_reader_job=job,
                     original_numeric_document_reports_complete=True, original_numeric_certificate_accepted=False,
                     historical_natural_closure_proven=False, original_nine_readers_retained=True,
                     new_independent_reader_required=True,
                     new_reader_is_not_a_Train_or_Native_retry=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = small(OWN / 'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_reader311_audit_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=D / 'Reviews/retained-reader311-audit-job-01', memory_bytes=512*1024**2,
                maximum_processes=8, maximum_wall_seconds=600) as owned:
            job = owned.wait()
        state['owned_job'] = job
        state['verification'] = dict(path=str(OUT / 'verification.json'), **record(OUT / 'verification.json'))
        assert natural(job) and small(OUT / 'verification.json')['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
