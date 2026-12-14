"""Linux memory-peak fixture; no neuron, training or scientific presentation."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time


def write(path, value):
    with path.open('x') as stream:json.dump(value, stream, indent=2); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    base = Path('/home/user/dendr-timelearner2'); host = Path('/home/user/timelearner-refactor')
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['kind'] == 'dendr_timelearner2_resource_usage_gate' and q['schema_version'] == 1
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    sdk = base/'sdk/elder-console-20261207-a1'; sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    for name in ['contained_process', 'contained_runner']:
        path = controls/(name+'.py'); assert hashlib.sha256(path.read_bytes()).hexdigest() == q['files'][path.name]
        full = 'Scripts.StructTrain.TimeLearner.'+name
        spec = importlib.util.spec_from_file_location(full, path); module = importlib.util.module_from_spec(spec)
        sys.modules[full] = module; spec.loader.exec_module(module)
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import snapshot, source_closure, applied_loader_environment
    from Scripts.StructTrain.TimeLearner.contained_process import inspect, stop, resource_usage
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    output = base/'readbacks'/q['job_id']; assert not output.exists(); output.mkdir()
    ledger = Reservations.open_existing(host/'resource-reservations.sqlite3')
    lease = ledger.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
        ((controls, 'read'), (sdk, 'read'), (output, 'write'))], ttl_seconds=600,
        demands=dict(slots=1, memory_bytes=1024**3, disk_bytes=256*1024**2))
    write(output/'reservation.json', lease); before = source_closure(sdk)
    contained = output/'process/contained'
    try:
        native_runtime = json.loads((base/'readbacks/elder-console-20261207-a1/NeuroModelerConsole-runtime.json').read_bytes())
        runtime = snapshot(sdk, Path(sys.executable).resolve(strict=True), Path(native_runtime['app_ini']['path']),
            Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data/build-cache/elder-console-20261207-a1/CMakeCache.txt'))
        write(output/'python-fixture-runtime.json', runtime); verify_runtime(runtime)
        script = output/'allocate.py'
        script.write_text('import time\nb=bytearray(160*1024**2)\nfor i in range(0,len(b),4096):b[i]=1\ntime.sleep(.4)\n')
        with applied_loader_environment(runtime):
            process = execute(runtime, ['-B', str(script)], output, output/'process', memory_bytes=512*1024**2,
                tasks=32, maximum_wall_seconds=60, resource_usage=True)
        assert process['execution'] == 'completed' and process['all_processes_closed'] and process['runtime_provenance'] == 'loaded_files_captured'
        terminal = inspect(contained); usage = resource_usage(contained)
        write(output/'native-closure.json', inspect(contained))
        peak = int(usage['kernel_values']['memory.peak'])
        result = dict(kind='dendr_timelearner2_resource_usage_gate_result', schema_version=1,
            execution='completed', validity='valid' if peak >= 160*1024**2 else 'invalid',
            maximum_fixture_allocation_bytes=160*1024**2, recorded_kernel_peak_bytes=peak,
            terminal_state=terminal, source_unchanged=source_closure(sdk) == before,
            full_runner_and_loaded_files_checked=True,
            fixture='Python allocation; NeuroModelerConsole not executed', scientific_trains=0, physical_windows=0)
        write(output/'terminal.json', result); assert result['validity'] == 'valid' and result['source_unchanged']
    finally:
        closed = not (contained/'request.json').exists() or stop(contained)['all_processes_closed']
        if closed:ledger.release(lease['token'], note='Operating-system memory-peak fixture closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
