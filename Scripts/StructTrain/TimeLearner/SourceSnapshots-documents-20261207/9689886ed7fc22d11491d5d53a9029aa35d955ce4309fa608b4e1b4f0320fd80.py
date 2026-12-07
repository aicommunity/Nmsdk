"""Validate finite inhibition launch inputs before starting a native model."""
import json
from pathlib import Path

from .native_evidence import require
from .runtime import file_record


def controller_process_memory(request):
    """Linux contains Native separately; Windows nests it in the parent Job."""
    kinds = {'timelearner_finite_inhibition_scientific_job': False,
             'timelearner_windows_finite_inhibition_train': True}
    require(type(request) is dict and request.get('kind') in kinds,
            'inhibition_launch_kind')
    values = [request.get(k) for k in ('controller_memory_bytes', 'native_memory_bytes')]
    require(all(type(v) is int and v > 0 for v in values),
            'inhibition_launch_memory_types')
    return sum(values) if kinds[request['kind']] else values[0]


def windows_control_assets(request, controls):
    """Bind the actual case's reference waveform, runtime, gate and wrapper.

    The runtime's executable/source validation remains with verify_runtime.
    This check only verifies the complete immutable file input set and does
    not launch Console or certify a platform waveform comparison.
    """
    require(request.get('kind') == 'timelearner_windows_finite_inhibition_train',
            'inhibition_windows_launch_kind')
    memory = controller_process_memory(request)
    controls = Path(controls).resolve(strict=True)
    records = {}
    for name, key in (('worker.py', 'worker_sha256'),
                      ('console-runtime.json', 'runtime_sha256'),
                      ('accepted-gate.json', 'gate_sha256')):
        records[name] = file_record(controls/name)
        require(records[name]['sha256'] == request[key],
                'inhibition_control_asset_changed:'+name)
    gate = json.loads((controls/'accepted-gate.json').read_bytes())
    case = request['case_id']
    source = case.replace('-Ns-', '-Rs-')
    require(gate.get('validity') == 'valid' and case in gate['preflights']
            and source in gate['effects'], 'inhibition_reference_case_not_in_gate')
    path = controls/'Linux-enabled-input0.csv'
    require(path.is_file(), 'inhibition_reference_trace_missing')
    records[path.name] = file_record(path)
    expected = gate['effects'][source]['traces']['enabled0']
    require(records[path.name]['size'] == expected['size'] and
            records[path.name]['sha256'] == expected['sha256'],
            'inhibition_reference_trace_changed')
    return dict(validity='valid_control_assets_only', case_id=case,
                reference_case_id=source, files=records,
                controller_process_memory_bytes=memory, Native_calls=0)
