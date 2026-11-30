"""Stop only the owned legacy P5 job after its complete local reference case."""
from __future__ import annotations
import argparse
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback

CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\076e0260')
ROOT_COMMIT = '076e0260e18ee2c1fbfcb40d5bd808868ee4ce65'
ATTEMPT = 'local-m4-full-076e0260-01'
NATIVE_PID, CREATION_MS = 1044, 1796049994219
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def record(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True); p.add_argument('--execute', action='store_true')
    a = p.parse_args(); sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    out = a.output.resolve(); need(out.is_relative_to(CONTROL) and not out.exists(), 'fresh_stop_receipt_required'); out.mkdir()
    result = {'kind': 'axone_local_m4_completed_reference_stop', 'schema_version': 1, 'complete': False,
              'execute_requested': a.execute, 'job_terminated': False, 'native_attempt': ATTEMPT,
              'root_commit': ROOT_COMMIT, 'full_p5_group_accepted': False, 'model_replayed': False,
              'recorded_utc': datetime.now(timezone.utc).isoformat(),
              'producer_sha256': record(Path(__file__))['sha256']}
    api = job = process = None
    try:
        waiting = read(CONTROL/'all-span-waiting-cancellation-01/result.json')
        need(waiting['complete'] is True and waiting['new_sdk_build_or_native_started'] is False and
             waiting['stopped_process_id'] == 13512 and not Path(r'C:\Projects\nmsdk-axone-sdks\1eef806c').exists(),
             'old_larger_queue_not_confirmed_unstarted')
        attempt = DATA/'NativeChecks'/ATTEMPT; process_dir = attempt/'native-gate/process'
        need(not (attempt/'result.json').exists() and not (process_dir/'result.json').exists(), 'native_job_already_terminal')
        request_path = process_dir/'request.json'; request = read(request_path)
        need(request['runtime']['source_closure']['root']['head'] == ROOT_COMMIT and
             request['maximum_wall_seconds'] == 21600 and request['cancel_file'] is None and
             request['working_directory'] == str(DATA/'Runtime/076e0260-release-01'), 'legacy_job_request_changed')
        need(any('--gtest_output=xml:' in s and ATTEMPT in s for s in request['arguments']), 'legacy_job_wrong_output')
        need(subprocess.check_output([GIT, '-C', str(SDK), 'rev-parse', 'HEAD']).decode().strip() == ROOT_COMMIT, 'legacy_sdk_changed')
        folder = attempt/'native-gate/native/AxoneLocalM4'
        completed = []
        for case_id in ('uniform_managed', 'uniform_teacher_plastic'):
            path = folder/case_id/'study.json'; study = read(path)
            need(study['complete'] is True and study['id'] == case_id, 'required_reference_case_not_complete')
            if case_id == 'uniform_teacher_plastic':
                need(study['training_presentations'] == 128, 'local_reference_not_all_declared_windows')
            completed.append({'id': case_id, 'study': record(path), 'windows': study['training_presentations']})
        csvs = sorted((folder/'uniform_teacher_plastic').glob('train*.csv.zlib'),
                      key=lambda path: int(path.name.split('.')[0][5:]) if path.name.split('.')[0][5:].isdigit() else -1)
        csvs = [path for path in csvs if path.name.split('.')[0][5:].isdigit()]
        need(len(csvs) == 128, 'local_reference_trace_inventory_not_complete')
        proxy = (csvs[-1].stat().st_mtime_ns-csvs[0].stat().st_mtime_ns)/1e9/127
        need(proxy > 0 and proxy*1024 > request['maximum_wall_seconds']*1.5, 'observed_cost_does_not_support_repartitioning')
        backend_path = SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'
        need(record(backend_path)['sha256'] == request['runtime']['build_flags']['windows_backend_sha256'], 'legacy_backend_changed')
        sys.path.insert(0, str(SDK))
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        api = _Windows(); kernel = C.WinDLL('kernel32', use_last_error=True)
        open_job = kernel.OpenJobObjectW; open_job.restype = W.HANDLE; open_job.argtypes = [W.DWORD, W.BOOL, W.LPCWSTR]
        open_process = kernel.OpenProcess; open_process.restype = W.HANDLE; open_process.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        job = open_job(0x4 | 0x8, False, request['job_name']); api.check(job)
        process = open_process(0x1000 | 0x100000, False, NATIVE_PID); api.check(process)
        creation, exited, kt, ut = W.FILETIME(), W.FILETIME(), W.FILETIME(), W.FILETIME()
        api.check(api.process_times(process, C.byref(creation), C.byref(exited), C.byref(kt), C.byref(ut)))
        created_ms = (((creation.dwHighDateTime << 32) | creation.dwLowDateTime)-116444736000000000)//10000
        need(created_ms == CREATION_MS and api.running(process), 'legacy_native_handle_reused_or_closed')
        path_buffer = C.create_unicode_buffer(32768); length = W.DWORD(len(path_buffer))
        api.check(api.image_name(process, 0, path_buffer, C.byref(length)))
        image = Path(path_buffer.value).resolve(strict=True); expected = request['runtime']['executable']
        need(image == Path(expected['path']).resolve(strict=True) and record(image)['sha256'] == expected['sha256'], 'legacy_native_image_changed')
        member = W.BOOL(); api.check(api.in_job(process, job, C.byref(member))); members = api.pids(job)
        need(member.value and NATIVE_PID in members and len(members) <= 8, 'legacy_native_not_in_named_owned_job')
        result.update(validation_complete=True, completed_reference_cases=completed, request=record(request_path),
            job_name=request['job_name'], job_members_before=members, native_creation_unix_ms=created_ms,
            between_window_files_seconds=proxy, forecast_local_1024_windows_seconds=proxy*1024,
            forecast_is_completed_series_measurement=False, reason='Complete engineering references retained; supersede infeasible six-hour combined pilot before validated feedback-observer optimization.')
        if a.execute:
            api.check(api.terminate_job(job, 1223)); result['job_terminated'] = True
            need(api.wait(process, 10000) == 0 and api.pids(job) == [], 'terminated_owned_job_has_not_closed')
            result.update(job_members_after=[], exit_code_requested=1223,
                standard_supervisor_left_alive_for_closure=True, original_files_modified=False)
        result['complete'] = True
    except Exception as error:
        result.update(error=str(error), traceback=traceback.format_exc())
    finally:
        if api and process:
            api.close(process)
        if api and job:
            api.close(job)
    result['finished_utc'] = datetime.now(timezone.utc).isoformat()
    (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('traceback', 'completed_reference_cases')}, ensure_ascii=False))
    return 0 if result['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
