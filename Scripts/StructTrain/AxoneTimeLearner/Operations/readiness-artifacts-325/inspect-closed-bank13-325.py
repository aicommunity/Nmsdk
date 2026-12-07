"""Read all six first-window bank-control failures; never rerun the model."""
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
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'bank13-diagnostics325-source-02'
OWNER = C/'bank13-diagnostics325-owner-02'
OUT = D/'Reviews/bank13-diagnostics325-02'
NATIVE = D/'NativeChecks/bank-targeted13-4429c5d8-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path.insert(0, str(SDK))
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
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2
    with path.open('xb') as stream:
        stream.write(raw)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def trace(path):
    assert 0 < path.stat().st_size <= 1024**2
    rows = []
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.reader(stream):
            if row and row[0] == 'tick':
                assert not rows and row == ['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output']
                continue
            assert 9 <= len(row) <= 64
            values = [float(value) for value in row]
            assert all(math.isfinite(value) for value in values)
            assert values[0] == len(rows) and abs(values[1]-len(rows)/2000.) <= 1e-12
            if rows:
                assert len(values) == len(rows[0])
            rows.append(values)
    assert len(rows) == 601
    result = dict(samples=len(rows), columns=len(rows[0]), simple_extrema_are_not_native_wave_assignments=True)
    for column, name in ((2,'source'),(3,'first_terminal'),(4,'last_terminal'),(8,'receiver_output')):
        result[name+'_onset_ticks'] = [i for i,row in enumerate(rows) if row[column] > .5 and (not i or rows[i-1][column] <= .5)]
    result['potentials'] = []
    for column, name in ((5,'soma_first'),(6,'soma_last'),(7,'lt_input')):
        values = [row[column] for row in rows]
        maxima = [i for i in range(1,len(rows)-1) if values[i] > values[i-1] and values[i] >= values[i+1]]
        top = sorted(maxima, key=lambda i:(-values[i],i))[:8]
        result['potentials'].append(dict(name=name, minimum=min(values), maximum=max(values), final=values[-1],
            above_1e_minus_6_model_units_samples=sum(value > 1e-6 for value in values),
            numerical_local_maximum_count=len(maxima),
            largest_local_maxima=[dict(tick=i,time_s=rows[i][1],value=values[i]) for i in sorted(top)]))
    return result


def physical_scalars(value, path=()):
    selected = {'Threshold','ThresholdOff','FeedbackGain','Resistance','NumExcitatorySynapses','NumInhibitorySynapses'}
    if isinstance(value,dict):
        for key,item in value.items():
            if key in selected and isinstance(item,(str,int,float,bool)):
                yield dict(path='/'.join(path+(key,)),value=item)
            elif key in selected and isinstance(item,dict) and isinstance(item.get('data'),dict):
                typed = item['data']
                kind, encoded = typed.get('type'), typed.get('value')
                if kind == 'binary64':
                    assert isinstance(encoded,str) and len(encoded) == 16
                    decoded = struct.unpack('>d',bytes.fromhex(encoded))[0]
                    assert math.isfinite(decoded)
                elif kind in ('signed_integer','unsigned_integer'):
                    decoded = int(encoded)
                else:
                    raise ValueError('unsupported_selected_physical_scalar:'+str(kind))
                yield dict(path='/'.join(path+(key,)),value=decoded,canonical_type=kind,canonical_value=encoded)
            if isinstance(item,(dict,list)):
                yield from physical_scalars(item,path+(key,))
    elif isinstance(value,list):
        for index,item in enumerate(value):
            if isinstance(item,(dict,list)):
                yield from physical_scalars(item,path+(str(index),))


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_bank13_retained_first_window_diagnostics', finished=False, complete=False,
        models_executed=False, training_repeated=False, physical_parameters_changed=False,
        native_failure_promoted=False, full_P8_accepted=False, cases=[])
    inputs = {}
    def document(path):
        inputs[str(path)] = record(path)
        return small(path)
    try:
        own = small(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        pack = C/own['pack']['name']
        assert record(pack) == {key:own['pack'][key] for key in ('bytes','sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=stream,
                capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        raw = subprocess.check_output([str(GIT), '-C', str(CACHE), 'show', own['root_commit']+':'+own['workspace_path']], creationflags=0x08000000)
        assert raw == Path(__file__).read_bytes()
        ast.parse(raw)
        process = document(NATIVE/'native-gate/process/result.json')
        terminal = document(NATIVE/'result.json')
        assert process['all_processes_closed'] and process['validity'] == 'valid' and process['returncode'] == 1 and not process['descendants_terminated']
        assert terminal['complete'] and not terminal['native_checks_passed'] and terminal['gate']['inventory']['observed'] == 13
        assert len(terminal['gate']['inventory']['failed_test_ids']) == 6
        for mode in ('Ns','Rs'):
            for family, directory, name, prefix in (
                ('managed','AxoneManagedTraining','Actual'+mode+'NormalizationWritesHaveADistinctDomain','probe'),
                ('peer','AxoneNativeProbe','Actual'+mode+'BankReplacementRefreshesOnlyItsRetainedFeedbackReceiver','private-peer-window'),
                ('interleaved','AxoneNativeProbe','Actual'+mode+'BankWritesAreValidatedBeforeTheLocalPeerResumes','interleaved_window')):
                folder = NATIVE/'native-gate/native'/directory/name
                control = document(folder/'normalization-control.json')
                assert control['actor_threshold_v'] == .0035 and control['physical_feedback_required'] is True
                windows = sorted(folder.glob(prefix+'*.csv'))
                assert [path.name for path in windows] == [prefix+'0.csv']
                proof = document(folder/(prefix+'0.json'))
                assert proof['capture_complete'] and proof['packet_preserved']
                observation = proof['evidence']['observation']
                assert observation['complete'] and observation['valid'] is False
                inputs[str(windows[0])] = record(windows[0])
                metrics = trace(windows[0])
                assert metrics['source_onset_ticks'] == [20,180]
                assert len(metrics['first_terminal_onset_ticks']) == len(metrics['last_terminal_onset_ticks']) == 2
                scalars = list(physical_scalars(proof.get('receiver_model_identity',{})))
                assert len(scalars) <= 128
                gains = [item['value'] for item in scalars if item['path'].endswith('/FeedbackGain')]
                thresholds = [item['value'] for item in scalars if item['path'].endswith('/Threshold')]
                assert len(gains) == 4 and all(value == 2. for value in gains)
                assert thresholds == [.0035]
                state['cases'].append(dict(family=family,mode=mode,test=name,
                    available_physical_windows=len(windows), source_packet_preserved=True,
                    native_observation_valid=False, native_observation_reasons=observation['reasons'],
                    native_peak_diagnostics=observation['peaks'], native_burst_assignments=observation['burst_assignments'],
                    prepared_keys=sorted(proof['evidence'].get('prepared',{})),
                    receiver_physical_scalars=scalars,trace=metrics,
                    training_attempt_report_present=(folder/'attempt.json').exists(),
                    private_mutation_report_present=(folder/'private-mutations.json').exists(),
                    peer_training_report_present=(folder/'private-actor-training.json').exists()))
        assert len(state['cases']) == 6
        assert all(record(path) == value for path,value in inputs.items())
        state.update(complete=True,producer_root=own['root_commit'],original_compiled_root=terminal['source_commit'],
            inputs=inputs,exact_case_count=6,physical_windows_read=6,samples_read=3606,
            original_inputs_unchanged=True,all_failures_precede_any_second_training_window=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = small(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_bank13_retained_diagnostics_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
            output=D/'Reviews/bank13-diagnostics325-job-02',memory_bytes=1024**3,
            maximum_processes=8,maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and small(OUT/'verification.json')['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
