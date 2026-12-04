"""Exercise the candidate capture backend with actual Windows child processes."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import unittest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sdk-source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--test', help='One existing test method, for a recorded targeted follow-up')
    args = p.parse_args()
    if os.name != 'nt' or socket.gethostname().upper() != 'AQUA3060':
        raise RuntimeError('capture_ready_tests_server15_required')
    sys.dont_write_bytecode = True
    source = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
    from Scripts.StructTrain.TimeLearner.tests.test_windows_process import WindowsProcessTest
    sdk = args.sdk_source.resolve(strict=True)
    before = source_closure(sdk)
    output = args.output.resolve()
    if output.exists() or not output.is_relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews')):
        raise RuntimeError('capture_ready_tests_fresh_review_required')
    output.mkdir()
    os.environ['TIMELEARNER_WINDOWS_SDK_SOURCE'] = str(sdk)
    os.environ['TIMELEARNER_WINDOWS_PROCESS_OUTPUT'] = str(output/'processes')
    if args.test:
        if not args.test.startswith('test_') or not callable(getattr(WindowsProcessTest, args.test, None)):
            raise RuntimeError('capture_ready_tests_unknown_method')
        suite = unittest.TestSuite([WindowsProcessTest(args.test)])
    else:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(WindowsProcessTest)
    with (output/'unittest.log').open('x', encoding='utf-8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    unchanged = source_closure(sdk) == before
    record = dict(kind='axone_capture_ready_windows_tests', schema_version=1,
                  successful=result.wasSuccessful() and unchanged, tests=result.testsRun,
                  failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                  selected_test=args.test,
                  original_sdk_unchanged=unchanged, models_executed=False,
                  test_children='owned Python protocol fixtures, not neuromodeler models',
                  candidate_backend=file_record(source/'Scripts/StructTrain/TimeLearner/windows_process.py'),
                  test_source=file_record(source/'Scripts/StructTrain/TimeLearner/tests/test_windows_process.py'),
                  scientific_runtime_admission_granted=False)
    with (output/'result.json').open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2); stream.write('\n')
    print(json.dumps(record))
    return 0 if record['successful'] and not result.skipped else 1


if __name__ == '__main__':
    raise SystemExit(main())
