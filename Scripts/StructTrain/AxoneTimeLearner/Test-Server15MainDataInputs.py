"""Run three existing Windows DATA-staging checks, with no native process."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', required=True, type=Path); p.add_argument('--output', required=True, type=Path)
    a = p.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    source = a.source_root.resolve(strict=True); output = a.output.resolve()
    assert output.is_relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Experiments')) and not output.exists()
    output.mkdir(parents=True); tempfile.tempdir = str(output)
    sys.path.insert(0, str(source))
    prefix = 'Scripts.StructTrain.TimeLearner.tests.test_native_gate_inputs.NativeGateInputsTest.'
    names = [prefix+name for name in ('test_exact_captured_bytes_and_descriptor_are_retained',
        'test_source_changed_after_capture_is_not_a_successful_gate',
        'test_staged_bytes_changed_by_native_process_are_rejected')]
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    stream = io.StringIO(); result = unittest.TextTestRunner(stream=stream).run(suite)
    state = {'kind': 'axone_main_windows_data_input_source_tests', 'schema_version': 1,
        'complete': result.testsRun == 3 and not result.skipped and result.wasSuccessful(),
        'testsRun': result.testsRun, 'skipped': len(result.skipped), 'errors': len(result.errors),
        'failures': len(result.failures), 'output': stream.getvalue(), 'selected_tests': names,
        'models_executed': False, 'native_process_created': False,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_records': [{'path': name, 'sha256': hashlib.sha256((source/name).read_bytes()).hexdigest()}
            for name in ('Scripts/StructTrain/TimeLearner/native_gate_inputs.py',
                         'Scripts/StructTrain/TimeLearner/tests/test_native_gate_inputs.py')]}
    (output/'result.json').write_text(json.dumps(state, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: state[key] for key in ('complete', 'testsRun', 'skipped', 'errors', 'failures', 'output')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
