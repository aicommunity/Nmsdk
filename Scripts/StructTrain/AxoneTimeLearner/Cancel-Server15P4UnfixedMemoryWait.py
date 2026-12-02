"""Cancel only the exact idle P4-06 waiter before its old coordinator runs."""
import base64
import ctypes as C
from ctypes import wintypes as W
import datetime
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import sys

CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
OWNER = CONTROL/'main-group-matrix-control-06'
LAUNCH_SHA = '7eedbd15393f036fd359ea410af85c3b7ed3a2888b1ff466f8a3d11720a37a6d'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def processes():
    code = ("@(Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -in @(10580,10712) -or "
            "$_.ParentProcessId -eq 10580 } | Select-Object ProcessId,ParentProcessId,ExecutablePath,CommandLine,"
            "@{n='creation_utc';e={$_.CreationDate.ToUniversalTime().ToString('o')}},"
            "@{n='creation_filetime';e={$_.CreationDate.ToUniversalTime().ToFileTimeUtc().ToString()}}) | ConvertTo-Json -Compress")
    p = subprocess.run(['powershell.exe', '-NoProfile', '-Command', code], capture_output=True, text=True, timeout=30)
    need(p.returncode == 0, 'cancellation_process_observation_failed')
    value = json.loads(p.stdout)
    return value if type(value) is list else [value]


def main():
    need(socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    sys.dont_write_bytecode = True
    result_path = OWNER/'cancellation-01.json'
    need(not result_path.exists() and sha(OWNER/'launch.json') == LAUNCH_SHA, 'fresh_exact_cancellation')
    launch, state, phase = (read(OWNER/n) for n in ('launch.json', 'state.json', 'progress.json'))
    need(launch['process_id'] == state['process_id'] == 10580 and
         launch['root_commit'] == state['root_commit'] == '696fc1a72bd6e5be97ed305c82c7c4689e32df1d' and
         launch['controller_source_commit'] == '62e158243f9a8dde335bb680eccd0898019b4944' and
         launch['process_creation_utc'] == '2026-12-02T11:54:56.9284240Z' and
         state['finished'] is False and state['complete'] is False and state['training_matrix_complete'] is False and
         phase['phase'] == 'waiting_for_actual_local_p6_completion', 'only_idle_P4_06_can_be_cancelled')
    need(all(not p.exists() for p in (OWNER/'generated', OWNER/'publication.json',
         Path(r'C:\Projects\nmsdk-axone-group-authoring\696fc1a7'))), 'P4_preparation_already_started')
    rows = processes()
    parent = [p for p in rows if p['ProcessId'] == 10580]
    p6 = [p for p in rows if p['ProcessId'] == 10712]
    need(len(parent) == len(p6) == 1 and parent[0]['creation_utc'] == launch['process_creation_utc'] and
         p6[0]['creation_utc'] == '2026-12-02T11:53:46.4779750Z', 'exact_P4_and_live_P6_required')
    match = re.search(r' -EncodedCommand ([A-Za-z0-9+/=]+)$', parent[0]['CommandLine'])
    need(match and base64.b64decode(match[1]).decode('utf-16-le') == launch['wrapper'], 'waiter_wrapper_changed')
    children = [p for p in rows if p['ParentProcessId'] == 10580]
    need(all(p['ExecutablePath'].lower() == r'C:\Windows\system32\conhost.exe'.lower() and
         p['CommandLine'].lower() == r'\??\C:\Windows\system32\conhost.exe 0x4'.lower() for p in children),
         'non_console_descendant_requires_inspection')
    need(len(children) <= 1, 'unexpected_console_descendants')
    sys.path.insert(0, r'C:\Projects\nmsdk-axone-sdks\5a7068e2')
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api = _Windows()
    kernel = C.WinDLL('kernel32', use_last_error=True)
    open_process = kernel.OpenProcess
    open_process.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    open_process.restype = W.HANDLE
    handles = []
    before = {name: sha(OWNER/name) for name in ('launch.json', 'state.json', 'progress.json')}
    try:
        for row in [parent[0], *children]:
            handle = open_process(0x00101001, False, row['ProcessId'])
            api.check(handle)
            handles.append((row, handle))
            identity = api.identity(handle)
            need(api.wait(handle, 0) == 258 and int(identity['creation_filetime'])//10 ==
                 int(row['creation_filetime'])//10 and identity['executable'].lower() == row['ExecutablePath'].lower(),
                 'retained_handle_identity_mismatch')
        need(before == {n: sha(OWNER/n) for n in before} and
             read(OWNER/'progress.json')['phase'] == 'waiting_for_actual_local_p6_completion', 'waiter_advanced')
        api.check(api.terminate_process(handles[0][1], 1460))
        need(api.wait(handles[0][1], 10000) == 0, 'exact_waiter_did_not_close')
        explicit_console_cleanup = False
        for row, handle in handles[1:]:
            if api.wait(handle, 2000) == 258:
                api.check(api.terminate_process(handle, 1460))
                explicit_console_cleanup = True
            need(api.wait(handle, 10000) == 0, 'owned_console_did_not_close')
        need(before == {n: sha(OWNER/n) for n in before}, 'original_waiter_evidence_changed')
        result = {'kind': 'axone_idle_P4_wait_cancellation', 'schema_version': 1,
            'cancelled_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'reason': 'old_P4_source_retains_the_exact_known_leaking_coordinator_blob_0ae7a9e8',
            'process_id': 10580, 'process_creation_utc': launch['process_creation_utc'],
            'retained_kernel_handles_used': True, 'all_owned_processes_closed': True,
            'original_state_and_launch_preserved': before, 'builds_started': False, 'models_executed': False,
            'scientific_conditions_changed': False, 'P6_process_not_terminated': 10712,
            'console_hosts': children, 'explicit_console_cleanup': explicit_console_cleanup,
            'producer_sha256': sha(Path(__file__))}
        with result_path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(result, stream, indent=2, allow_nan=False); stream.write('\n')
        print(json.dumps(result))
    finally:
        for row, handle in handles:
            api.close(handle)


if __name__ == '__main__':
    main()
