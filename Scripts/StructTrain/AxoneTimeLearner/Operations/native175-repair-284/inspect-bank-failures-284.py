"""Read retained failed-fixture metadata; calculate/import no models."""
import ast, hashlib, json, os, socket, subprocess, sys, traceback
from collections import Counter
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'native175-repair284-source-01'
OWNER = C/'native175-repair284-inspection-owner-01'
REVIEW = D/'Reviews/native175-repair284-inspection-01'
NATIVE = D/'NativeChecks/private-peer-foundations175-ce7def2e-01/native-gate'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent)+os.pathsep+os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path, maximum=8*1024**2):
    assert 0 < Path(path).stat().st_size <= maximum
    return json.loads(Path(path).read_bytes())


def record(path):
    with Path(path).open('rb') as stream:
        return dict(bytes=Path(path).stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    text = json.dumps(value, indent=2)+'\n'
    assert len(text.encode()) <= 1024**2
    path.write_text(text)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_native175_retained_bank_failure_inspection', finished=False, complete=False, models_executed=False,
                 training_repeated=False, original_failure_promoted=False, corrected_fixture_executed=False, cases=[])
    inputs = []

    def document(path):
        value = small(path)
        inputs.append(dict(path=str(path), **record(path)))
        return value

    try:
        manifest = small(OWN/'source.json', 1024**2)
        assert record(__file__) == manifest['entry_record']
        pack = C/manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        raw = subprocess.check_output([str(GIT), '-C', str(CACHE), 'show', manifest['root_commit']+':'+manifest['workspace_path']], creationflags=0x08000000)
        assert raw == Path(__file__).read_bytes()
        ast.parse(raw)
        job = document(NATIVE/'process/result.json')
        gate = document(NATIVE/'result.json')
        assert job['all_processes_closed'] and job['returncode'] == 1 and gate['inventory']['expected'] == gate['inventory']['observed'] == 175
        assert len(gate['inventory']['failed_test_ids']) == 5
        for mode in ('Ns', 'Rs'):
            name = 'Actual'+mode+'NormalizationWritesHaveADistinctDomain'
            directory = NATIVE/'native/AxoneManagedTraining'/name
            report = document(directory/'attempt.json')
            receipts = document(directory/'private-mutations.json')
            assert report['kind'] == 'axone_managed_training_attempt' and report['source_isi_s'] == [.01, .08]
            candidates = [r for r in report['journal'] if r['kind'] == 'candidate_measurement']
            state['cases'].append(dict(test=name, family='managed', state=report['state'], training_complete=report['training_complete'],
                requested_presentations=report['requested_presentations'], actual_presentations=report['actual_presentations'],
                completed_observations=report['completed_observations'], maximum_presentations=report['maximum_presentations'],
                transactions=dict(Counter(r['transaction'] for r in receipts)), candidate_measurements=candidates,
                purposes=dict(Counter(r.get('purpose', '') for r in report['journal'] if r['kind'] == 'presentation')),
                final_certificate=report.get('final_certificate')))
            peer_name = 'Actual'+mode+'BankReplacementRefreshesOnlyItsRetainedFeedbackReceiver'
            directory = NATIVE/'native/AxoneNativeProbe'/peer_name
            report = document(directory/'private-peer-cohort.json')
            steps = report['verified_private_steps']
            assert report['kind'] == 'axone_arbor_training_controller_cohort'
            proof_files = sorted(p for p in directory.iterdir() if p.name.startswith('private-peer-window') and p.suffix == '.json')
            assert len(proof_files) <= 256
            windows = []
            for path in proof_files:
                proof = document(path)
                evidence = proof['evidence']
                prepared, observation = evidence.get('prepared'), evidence.get('observation')
                windows.append(dict(name=path.name, capture_complete=proof['capture_complete'], packet_preserved=proof['packet_preserved'],
                    requested_specification=evidence.get('requested_specification'),
                    prepared_keys=sorted(prepared) if type(prepared) is dict else None,
                    observation_keys=sorted(observation) if type(observation) is dict else None,
                    observation={k: v for k, v in (observation or {}).items() if k not in ('samples', 'trace', 'raw_samples')}))
            state['cases'].append(dict(test=peer_name, family='peer', cohort_phase=report['phase'],
                private_step_count=len(steps), steps=steps, physical_window_count=len(windows), windows=windows))
        for row in inputs:
            assert record(row['path']) == {k: row[k] for k in ('bytes', 'sha256')}
        state.update(complete=True, producer_root=manifest['root_commit'], inputs=inputs, exact_case_count=len(state['cases']),
                     source_metadata_unchanged=True, original_compiled_root='ce7def2ee29790f77d791f5d43e3da7780ab3fb6')
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(OWN/'source.json', 1024**2)
    assert record(__file__) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_native175_bank_inspection_owner', finished=False, complete=False, models_executed=False)
    save(OWNER/'result.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=D/'Reviews/native175-repair284-inspection-job-01',
                         memory_bytes=1024**3, maximum_processes=16, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = small(REVIEW/'verification.json', 1024**2)
        state['verification'] = dict(path=str(REVIEW/'verification.json'), **record(REVIEW/'verification.json'))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
        assert job['all_processes_closed'] and not job['descendants_terminated'] and proof['finished'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
