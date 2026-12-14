"""Finite Native regression gate for the uncommitted numerical preview.

This worker runs exactly four declared tests in the already closed M40 SDK.
It neither launches training nor changes a model used by another study.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
import traceback

BASE = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
HOST = Path('/media/user/Data/TimeLearnerRefactor')
GIB = 1024**3
TESTS = ['DendrNumericalPreview.'+name for name in (
    'ClassicSafeAndUnsafeRemainStrict', 'BranchSafeAndUnsafeRemainStrict',
    'ClassicOccupiedOwnerIsUnchanged', 'BranchOccupiedOwnerIsUnchanged')]


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True)
    q = json.loads((controls/'request.json').read_bytes())
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_numerical_preview_gate' and q['schema_version'] == 1
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    sdk = BASE/'sdk/m40-sdk-20261207-a3'; build = BASE/'readbacks/m40-sdk-20261207-a3'
    terminal = json.loads((build/'terminal.json').read_bytes())
    assert terminal['validity'] == 'valid' and terminal['execution'] == 'completed' and terminal['source_unchanged']
    assert not (build/'failure.json').exists()
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    runtime_path = build/'Test_PulseLib_StorageComponents-runtime.json'; runtime = load(runtime_path)
    before = source_closure(sdk); require(before == runtime['source_closure'], 'preview_gate_source_changed')
    verify_runtime(runtime)
    output = BASE/'readbacks'/q['job_id']; require(not output.exists(), 'preview_gate_new_output')
    require(shutil.disk_usage(BASE).free >= 66*GIB, 'preview_gate_initial_space')
    output.mkdir(); registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    lease = None; last = time.monotonic()
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (build, 'read'), (output, 'write'))],
            ttl_seconds=1800, demands=dict(slots=1, memory_bytes=3*GIB, disk_bytes=2*GIB))
        write(output/'reservation.json', lease)
        specification = dict(kind='timelearner_native_test_gate', schema_version=6,
            runtime_manifest=str(runtime_path), source_root=str(sdk), expected_test_ids=TESTS,
            maximum_wall_seconds=900, asan_options='', cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=2*GIB, tasks=128), data_inputs=[], artifact_directories={})
        write(output/'specification.json', specification)
        # A finite 900 s child is below the reservation TTL; no lease renewal
        # or retry can conceal a timeout or an assertion failure.
        result = run_native_gate(output/'specification.json', output/'gate')
        require(shutil.disk_usage(BASE).free >= 64*GIB and time.monotonic()-last < 1700,
                'preview_gate_resource_budget')
        require(source_closure(sdk) == before, 'preview_gate_source_changed'); verify_runtime(runtime)
        write(output/'terminal.json', dict(kind='dendr_timelearner2_numerical_preview_gate_result', schema_version=1,
            execution='completed', validity=result['validity'], assertion_status=result['assertion_status'],
            result=result, scientific_trains=0, scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None)); raise
    finally:
        contained = output/'gate/process/contained'
        closed = not (contained/'request.json').exists()
        if not closed:
            state = inspect(contained); closed = state['all_processes_closed']
            write(output/'native-closure.json', state)
        if lease and closed:registry.release(lease['token'], note='Declared numerical preview regression group closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
