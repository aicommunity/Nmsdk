"""Read the original closed teacherless failure and its retained teacher control.

No native binary, model, Train, Cal or Test is executed. All numerical work is
performed on .15 inside a bounded Windows Job, against selected sealed members.
"""
import ast
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'receiver-feedback378-source-02'
OWNER = C/'receiver-feedback378-owner-02'
OUT = D/'Reviews/receiver-feedback378-02'
NATIVE = D/'NativeChecks/readiness21-686-n14-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path, maximum=1024**2):
    path = Path(path)
    assert 0 < path.stat().st_size <= maximum
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    before = path.stat()
    with path.open('rb') as stream:
        value = dict(bytes=before.st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())
    after = path.stat()
    assert (before.st_size, before.st_mtime_ns, before.st_ino) == (after.st_size, after.st_mtime_ns, after.st_ino)
    return value


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def blob(repo, commit, path):
    result = subprocess.run([str(GIT), '-C', str(repo), '--work-tree='+str(repo),
                             'show', commit+':'+path], capture_output=True, creationflags=0x08000000)
    assert result.returncode == 0, result.stderr.decode(errors='replace')
    assert len(result.stdout) <= 1024**2
    return result.stdout


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            result = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']),
                                     'index-pack', '--stdin'], stdin=stream, capture_output=True,
                                    creationflags=0x08000000)
        assert result.returncode == 0, result.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == blob(CACHE, own['root_commit'], row['workspace_path'])
        if path.suffix == '.py':
            ast.parse(path.read_bytes())
    policy_path = OWN/'protocol.json'
    assert record(policy_path) == own['policy_record']
    assert policy_path.read_bytes() == blob(CACHE/'Bin', own['bin_commit'], own['policy_workspace_path'])
    link = subprocess.check_output([str(GIT), '-C', str(CACHE), 'rev-parse', own['root_commit']+':Bin'],
                                   creationflags=0x08000000).decode().strip()
    assert link == own['bin_commit']
    policy = read(policy_path)
    assert policy['kind'] == 'axone_retained_receiver_feedback_diagnosis_protocol'
    assert policy['schema_version'] == 1 and policy['models_executed'] is False
    assert policy['training_repeated'] is False and policy['full_P8_accepted'] is False
    assert policy['limits'] == dict(memory_bytes=3*1024**3, maximum_processes=8, maximum_wall_seconds=900)
    return own, policy


def onsets(rows, column, threshold=.5):
    return [i for i, row in enumerate(rows) if row[column] > threshold
            and (i == 0 or rows[i-1][column] <= threshold)]


def trace(path):
    assert 0 < path.stat().st_size <= 1024**2
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = [[float(x) for x in row] for row in csv.reader(stream)]
    assert len(rows) == 601
    for i, row in enumerate(rows):
        assert len(row) == 14 and all(math.isfinite(value) for value in row)
        assert row[0] == i and abs(row[1]-i/2000.) <= 1e-12
    return rows


def close(actual, expected):
    assert math.isclose(actual, expected, rel_tol=1e-11, abs_tol=1e-13), (actual, expected)


def verify_rule(rows, journal, rules, threshold):
    """Cross-read CSV edges, native event journal, and the declared trace rule."""
    expected_events = []
    sums = [0., 0.]
    states = [dict(time=0., arrival=0., arrival_age=0., feedback=0., feedback_age=0.) for _ in rules]
    for tick, row in enumerate(rows):
        for path, parameters in enumerate(rules):
            arrival = row[3+path] > .5 and (not tick or rows[tick-1][3+path] <= .5)
            feedback = row[12+path] > threshold and (not tick or rows[tick-1][12+path] <= threshold)
            previous = states[path]
            age = (row[1]-previous['time'])/parameters['trace_time_constant_s']
            decay = math.exp(-age)
            before = dict(time=row[1], arrival=previous['arrival']*decay,
                          arrival_age=previous['arrival_age']*decay+previous['arrival']*age*decay,
                          feedback=previous['feedback']*decay,
                          feedback_age=previous['feedback_age']*decay+previous['feedback']*age*decay)
            lead = (parameters['desired_lead_s']+parameters['declared_feedback_latency_s'])/parameters['trace_time_constant_s']
            delta = 0.
            if feedback:
                delta += before['arrival_age']-lead*before['arrival']
            if arrival:
                delta -= before['feedback_age']+lead*before['feedback']
            if arrival and feedback:
                delta -= lead
            delta *= parameters['learning_rate_s']
            after = dict(before)
            after['arrival'] += int(arrival)
            after['feedback'] += int(feedback)
            states[path] = after
            sums[path] += delta
            if arrival or feedback:
                expected_events.append(dict(tick=tick, path=path, arrival_edge=arrival,
                                            feedback_edge=feedback, before=before, after=after,
                                            delay_increment_s=delta))
    actual_events = journal['local_events']
    assert len(actual_events) == len(expected_events)
    for actual, expected in zip(actual_events, expected_events):
        for key in ('tick', 'path', 'arrival_edge', 'feedback_edge'):
            assert actual[key] == expected[key]
        close(actual['time'], rows[expected['tick']][1])
        for key in ('before', 'after'):
            assert set(actual[key]) == set(expected[key])
            for name in expected[key]:
                close(actual[key][name], expected[key][name])
        close(actual['delay_increment_s'], expected['delay_increment_s'])
    return sums


def physical_scalars(value, path=()):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('Threshold', 'FeedbackGain') and isinstance(item, dict) and isinstance(item.get('data'), dict):
                typed = item['data']
                assert typed['type'] == 'binary64'
                decoded = struct.unpack('>d', bytes.fromhex(typed['value']))[0]
                assert math.isfinite(decoded)
                yield dict(path='/'.join(path+(key,)), value=decoded)
            if isinstance(item, (dict, list)):
                yield from physical_scalars(item, path+(key,))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, (dict, list)):
                yield from physical_scalars(item, path+(str(index),))


def analyze_case(name, manifest, inputs):
    prefix = 'native-gate/native/AxoneNativeProbe/'+name+'/'
    entries = {path: value for path, value in manifest['files'].items() if path.startswith(prefix)}
    assert len(entries) == 33
    assert sum(value['bytes'] for value in entries.values()) <= 64*1024**2
    for relative, expected in entries.items():
        assert '..' not in relative and not Path(relative).is_absolute()
        path = NATIVE/relative
        assert record(path) == {key: expected[key] for key in ('bytes', 'sha256')}
        inputs[str(path)] = {key: expected[key] for key in ('bytes', 'sha256')}
    folder = NATIVE/prefix
    assert {path.name for path in folder.iterdir()} == {Path(path).name for path in entries}
    report = read(folder/'interleaved-training.json')
    assert report['phase'] == 'Complete' and report['training_complete'] is True
    assert report['fresh_joint_pattern_readouts_complete'] is True and report['full_P8_accepted'] is False
    assert report['classifier_accepted'] is False and report['sessions_restarted'] is False
    assert report['original_reference_barrier_complete'] is True
    sessions = report['cohort']['sessions']
    assert len(sessions) == 2 and report['closed_training_cohort']['sessions'] == []
    by_id = {}
    for session in sessions:
        assert session['stage'] == 'before_detach' and session['receiver_id'] not in by_id
        training = session['training']
        assert training['kind'] == 'axone_local_training_attempt'
        assert training['actual_presentations'] == training['completed_observations'] == 6
        assert training['frequency_hz'] == 2000 and training['window_end_tick'] == 600
        assert training['plasticity_enabled'] is True and len(training['rules']) == 2
        assert len(training['journal']) == 6 and len(training['edit_journal']) == 2
        by_id[session['receiver_id']] = training
    windows = []
    totals = dict(source_events=0, selected_receiver_events=0, origin_events=0,
                  delivered_events=0, local_event_records=0, changed_steps=0)
    edit_ordinals = {receiver: 0 for receiver in by_id}
    for index, presentation in enumerate(report['presentations']):
        rows = trace(folder/('interleaved_window'+str(index)+'.csv'))
        evidence = read(folder/('interleaved_window'+str(index)+'.json'))
        assert evidence['capture_complete'] is True and evidence['packet_preserved'] is True
        training = by_id[presentation['receiver_id']]
        journal = [value for value in training['journal'] if value['trial_id'] == presentation['trial_id']
                   and value['run_id'] == presentation['run_id']]
        assert len(journal) == 1 and journal[0]['purpose'] == presentation['purpose']
        journal = journal[0]
        expected_source = [20, 180 if presentation['receiver_id'] == 'r1' else 160]
        assert onsets(rows, 2) == expected_source == evidence['source_onset_ticks']
        assert [onsets(rows, 3), onsets(rows, 4)] == evidence['terminal_onset_ticks']
        mode = training['feedback_context']['mode']
        assert mode in ('receiver_activity', 'physical_teacher')
        selected = 9+int(presentation['receiver_id'][1:])-1
        assert all(row[8] == row[selected] for row in rows)
        if mode == 'receiver_activity':
            assert all(row[11] == row[8] for row in rows)
            assert 'teacher_normalized_model' not in training['feedback_context']
        threshold = training['feedback_event_threshold']
        origin = onsets(rows, 11, threshold)
        delivered = [onsets(rows, column, threshold) for column in (12, 13)]
        assert all(ticks == [tick+4 for tick in origin] for ticks in delivered)
        assert all(rows[-1][column] <= threshold for column in (11, 12, 13))
        increments = None
        if presentation['purpose'] == 'LocalPlasticity':
            increments = verify_rule(rows, journal, training['rules'], threshold)
            ordinal = edit_ordinals[presentation['receiver_id']]
            edit = training['edit_journal'][ordinal]
            edit_ordinals[presentation['receiver_id']] += 1
            assert edit['learning_presentation'] == ordinal+1
            for actual, expected in zip(edit['increments_s'], increments):
                close(actual, expected)
            latent = min(max(edit['before_latent_ticks'][0]+increments[0]*2000., 1.), 1200.)
            close(edit['proposed_latent_ticks'][0], latent)
            assert edit['proposed_ticks'][0] == math.floor(latent+.5)
            assert edit['after_ticks'] == edit['proposed_ticks']
            assert edit['after_ticks'][-1] == edit['before_ticks'][-1] == 4
            assert edit['changed'] == (edit['before_ticks'] != edit['after_ticks'])
            totals['changed_steps'] += int(edit['changed'])
        else:
            assert journal['local_events'] == []
        totals['source_events'] += len(expected_source)
        totals['selected_receiver_events'] += len(onsets(rows, 8))
        totals['origin_events'] += len(origin)
        totals['delivered_events'] += sum(map(len, delivered))
        totals['local_event_records'] += len(journal['local_events'])
        windows.append(dict(index=index, receiver=presentation['receiver_id'], purpose=presentation['purpose'],
                            source_onset_ticks=expected_source, selected_receiver_onset_ticks=onsets(rows, 8),
                            all_receiver_onset_ticks=[onsets(rows, 9), onsets(rows, 10)],
                            feedback_origin_onset_ticks=origin, feedback_delivered_onset_ticks=delivered,
                            terminal_onset_ticks=[onsets(rows, 3), onsets(rows, 4)],
                            decision_potential_range_model_units=[min(row[7] for row in rows), max(row[7] for row in rows)],
                            replayed_increments_s=increments,
                            receiver_physical_scalars=list(physical_scalars(evidence['receiver_model_identity']))))
    assert len(windows) == 12 and all(value == 2 for value in edit_ordinals.values())
    assert len(report['private_steps']) == 4
    assert sum(int(value['tree_changed']) for value in report['private_steps']) == totals['changed_steps']
    assert not any(value['receiving_bank_changed'] for value in report['private_steps'])
    result = dict(case=name, files=len(entries), samples=12*601, windows=windows, totals=totals,
                  feedback_mode=next(iter(by_id.values()))['feedback_context']['mode'],
                  sessions={key: dict(state=value['state'], source_isi_s=value['source_isi_s'],
                                      rules=value['rules'], edits=value['edit_journal']) for key, value in by_id.items()},
                  session_journals_found_in='cohort.sessions.after_detach',
                  pre_detach_snapshot_contains_no_closed_session_journals=True,
                  classification_evaluated=False, full_P8_accepted=False)
    if result['feedback_mode'] == 'receiver_activity':
        result['quiet_receiver_zero_feedback_zero_update'] = (
            totals['selected_receiver_events'] == totals['origin_events'] == totals['delivered_events'] == 0
            and all(delta == 0. for window in windows for delta in (window['replayed_increments_s'] or []))
            and totals['changed_steps'] == 0)
    return result


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_receiver_feedback_diagnosis', complete=False,
                 models_executed=False, training_repeated=False, original_failure_preserved=True,
                 original_engineering_gate_accepted=False, full_P8_accepted=False)
    inputs = {}
    try:
        own, policy = declaration()
        for key, reference in policy['closed_records'].items():
            assert record(reference['path']) == {name: reference[name] for name in ('bytes', 'sha256')}
            inputs[reference['path']] = {name: reference[name] for name in ('bytes', 'sha256')}
        original = read(policy['closed_records']['independent_reading']['path'])
        assert original['complete'] and original['independent_reading_complete'] and original['capture_complete']
        assert original['junit_complete'] and original['original_native_checks_passed'] is False
        assert original['engineering_gate_accepted'] is False and original['full_P8_accepted'] is False
        original_owner = read(policy['closed_records']['independent_reader_owner']['path'])
        assert original_owner['finished'] and original_owner['complete'] and natural(original_owner['owned_job'])
        manifest = read(policy['closed_records']['seal_manifest']['path'])
        assert manifest['file_count'] == 1174 and manifest['total_bytes'] == 2630807425
        assert isinstance(manifest['files'], dict)
        cases = []
        for index, name in enumerate(policy['cases']):
            case = analyze_case(name, manifest, inputs)
            # Retain each completed numerical read even if a later comparison fails.
            save(OUT/('case-'+str(index)+'.json'), case)
            cases.append(case)
        assert len(cases) == 2
        quiet, teacher = cases
        assert quiet['feedback_mode'] == 'receiver_activity' and teacher['feedback_mode'] == 'physical_teacher'
        for receiver in ('r1', 'r2'):
            for key in ('source_isi_s', 'rules'):
                assert quiet['sessions'][receiver][key] == teacher['sessions'][receiver][key]
            assert quiet['sessions'][receiver]['edits'][0]['before_ticks'] == teacher['sessions'][receiver]['edits'][0]['before_ticks'] == policy['initial_delay_ticks'][receiver]
        assert all(record(path) == expected for path, expected in inputs.items())
        save(OUT/'case-reading.json', dict(cases=cases, inputs=inputs, potential_units='arbitrary_model_units'))
        state.update(complete=True, producer_root=own['root_commit'], files_verified=66,
                     physical_windows_read=24, samples_read=14424, raw_inputs_unchanged=True,
                     report_journals_cross_read_against_raw_csv=True,
                     rule_replay_checked_against_native_event_and_edit_journals=True,
                     quiet_receiver_zero_feedback_zero_update=quiet['quiet_receiver_zero_feedback_zero_update'],
                     teacher_control_has_feedback=teacher['totals']['origin_events'] > 0,
                     teacher_control_has_actual_delay_changes=teacher['totals']['changed_steps'] > 0,
                     all_four_sessions_remain_outside_tolerance=all(
                         session['state'] == 'OutsideTolerance' for case in cases for session in case['sessions'].values()),
                     cases=[dict(case=case['case'], feedback_mode=case['feedback_mode'], **case['totals']) for case in cases],
                     retained_detail_record=dict(path=str(OUT/'case-reading.json'), **record(OUT/'case-reading.json')),
                     limitations=['Engineering M2/2kHz, not M4/20kHz scientific training.',
                                  'No retained active own-receiver positive plasticity control in this pair.',
                                  'Original 20/21 JUnit outcome and failed unconditional plasticity assertion remain unchanged.',
                                  'A new declared active own-feedback control is still required.'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_receiver_feedback_diagnosis_owner', complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'receiver-feedback378-job-02', memory_bytes=3*1024**3,
                         maximum_processes=8, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
