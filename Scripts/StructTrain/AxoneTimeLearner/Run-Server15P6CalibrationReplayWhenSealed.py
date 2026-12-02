"""Wait for the ten audited span25 outcomes, then compare their saved Cal traces."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

ROOT = 'e61b9117958195a44f1b07d0f298c6d9ad79cb84'
LAUNCH_SHA = '7bd8843e1f3a64efb079b6911aca044ca01a9a7a7ca3844d653e69f91a374800'
READER_SHA = '56e0cbb67432e20188b43fb54bfb36ceeed8f1ba187e54beae57d7352deb5fab'
ARCHIVE_SHA = '338c2cdef701c0445cc0d7c6f22429615c1feba76021492f0096db13eed09cf6'
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWNER = CONTROL / 'p6-calibration-replay-wait-01'
PARENT = CONTROL / 'lineage-evaluation-v4-matrix-control-01'
MATRIX = DATA / 'Experiments/local-p6-group-matrix-e61b9117-execution-01/result.json'
GROUP = DATA / 'Seals/local-p6-native-e61b9117-span25-01/pointer.archive.json'
ANALYSIS = DATA / 'Experiments/p6-calibration-replay-e61b9117-01'
SPANS = (25,50,100,200,480)
METHODS = ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def ready_cases(matrix):
    need(matrix.get('root_commit') == ROOT and
         matrix.get('kind') == 'axone_local_evaluation_group_matrix_dispatch', 'replay_wait_wrong_matrix')
    ids = [row['case_id'] for row in matrix['cases']]
    expected = {f'span{span}_{initial}_{method}' for span in SPANS
                for initial in ('uniform','hetero') for method in METHODS}
    need(len(ids) == len(set(ids)) and set(ids) <= expected, 'replay_wait_duplicate_or_unknown_case')
    return {case for case in expected if case.startswith('span25_')} <= set(ids)


def owner_decision(owner, state, actual_creation, ready):
    need(owner.get('root_commit') == state.get('root_commit') == ROOT and
         owner.get('process_id') == state.get('process_id') and
         state.get('kind') == 'axone_lineage_evaluation_recovery_matrix' and
         state.get('new_training') is False, 'replay_wait_parent_identity_changed')
    # Later failures of other durations do not erase already audited span25 data.
    if ready:
        return 'compare'
    live = actual_creation == owner['process_creation_utc']
    if state.get('finished') is True:
        if live:
            return 'wait'
        raise RuntimeError('replay_wait_parent_closed_without_ten_audited_span25_cases')
    need(live, 'replay_wait_parent_missing_without_terminal_state')
    return 'wait'


def process_creation(pid):
    command = "Get-CimInstance Win32_Process -Filter 'ProcessId=" + str(pid) + "' | ForEach-Object {$_.CreationDate.ToUniversalTime().ToString('o')}"
    value = subprocess.run(['powershell.exe','-NoProfile','-Command',command],
                           capture_output=True, check=True, timeout=30)
    return value.stdout.decode().strip() or None


def main(args):
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    need(OWNER.is_dir() and not (OWNER/'state.json').exists(), 'replay_wait_fresh_owner_required')
    here = Path(__file__).resolve().parent
    reader = here/'Compare-Server15P6CalibrationReplay.py'
    archive = here/'Seal-Server15Attempt.py'
    need(sha(reader) == READER_SHA and sha(archive) == ARCHIVE_SHA and
         sha(PARENT/'launch.json') == LAUNCH_SHA, 'replay_wait_qualified_sources_or_parent_changed')
    state = dict(kind='axone_p6_calibration_replay_wait', schema_version=1,
        producer_commit=args.producer_commit, producer_sha256=sha(__file__),
        process_id=os.getpid(), root_commit=ROOT, finished=False, complete=False,
        models_executed=False, new_training=False, classification_attested=False,
        replay_comparison_complete=False, phase='waiting_for_ten_audited_span25_cases')
    def save():
        temporary = OWNER/'state.tmp.json'
        temporary.write_text(json.dumps(state,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
        temporary.replace(OWNER/'state.json')
    def child(command, stem):
        with (OWNER/(stem+'.stdout.log')).open('xb') as out, (OWNER/(stem+'.stderr.log')).open('xb') as err:
            return subprocess.run(command,stdout=out,stderr=err,timeout=1800).returncode
    save()
    try:
        owner = read(PARENT/'launch.json')
        deadline = time.monotonic() + 7*86400
        while True:
            need(sha(PARENT/'launch.json') == LAUNCH_SHA, 'replay_wait_parent_launch_changed')
            need(time.monotonic() < deadline, 'replay_wait_deadline_without_model_retry')
            try:
                parent = read(PARENT/'state.json')
                matrix = read(MATRIX)
                creation = process_creation(owner['process_id'])
            except (FileNotFoundError, json.JSONDecodeError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as error:
                # The primary matrix rewrites its JSON in place. A partial read
                # or a failed observation says nothing about process termination.
                state['last_observation_retry'] = type(error).__name__
                save();time.sleep(15);continue
            ready = ready_cases(matrix)
            state['audited_span25_cases'] = sum(r['case_id'].startswith('span25_') for r in matrix['cases'])
            state['parent_process_observed_live'] = creation == owner['process_creation_utc']
            save()
            if owner_decision(owner,parent,creation,ready) == 'compare':
                break
            time.sleep(15)
        need(GROUP.is_file() and not ANALYSIS.exists(), 'replay_wait_closed_group_and_fresh_analysis_required')
        state['phase'] = 'comparing_closed_calibration_traces';save()
        code = child([sys.executable,'-I','-S','-B',str(reader),'--source-root',
            r'C:\Projects\nmsdk-axone-sdks\e61b9117','--root-commit',ROOT,
            '--native-group-pointer',str(GROUP),'--output',str(ANALYSIS)], 'comparison')
        if (ANALYSIS/'result.json').is_file():
            for options,stem in [(['--attempt',str(ANALYSIS),'--role','analysis','--seal-id',ANALYSIS.name], 'seal'),
                                 (['--verify-pointer',str(DATA/'Seals'/ANALYSIS.name/'pointer.archive.json')], 'verify')]:
                need(child([sys.executable,'-I','-S','-B',str(archive),'--data-root',str(DATA),
                    '--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154',*options],stem) == 0,
                    'replay_wait_archive_or_readback_failed')
        need(code == 0, 'replay_wait_comparison_failed_no_model_retry')
        result = read(ANALYSIS/'result.json')
        need(result['analysis_complete'] is True and result['windows'] == 136 and
             result['all_csv_bytes_equal'] is True, 'replay_wait_incomplete_comparison')
        state.update(complete=True,replay_comparison_complete=True,phase='replay_comparison_archived',
            analysis_pointer=str(DATA/'Seals'/ANALYSIS.name/'pointer.archive.json'))
    except Exception:
        state['error'] = traceback.format_exc()
    finally:
        state.update(finished=True,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        save()
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--producer-commit', required=True)
    raise SystemExit(main(parser.parse_args()))
