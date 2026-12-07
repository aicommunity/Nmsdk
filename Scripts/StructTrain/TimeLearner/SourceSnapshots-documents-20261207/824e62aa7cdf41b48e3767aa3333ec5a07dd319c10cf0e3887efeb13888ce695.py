"""Read retained launch assets; never start Console or manufacture waveforms."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner.inhibition_launch import (
    controller_process_memory, windows_control_assets)


class ActualLaunchAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get('TIMELEARNER_INHIBITION_LAUNCH_CORPUS')
        if not value:
            raise unittest.SkipTest('Explicit actual two-case launch corpus required')
        cls.root = Path(value).resolve(strict=True)
        cls.cases = [cls.root/n for n in ('segment-ei', 'next-segment')]
        cls.requests = [json.loads((p/'request.json').read_bytes()) for p in cls.cases]
        cls.linux = json.loads((cls.root/'linux-request.json').read_bytes())

    def test_complete_actual_assets(self):
        for request, path in zip(self.requests, self.cases):
            with self.subTest(case=request['case_id']):
                result = windows_control_assets(request, path)
                self.assertEqual(result['validity'], 'valid_control_assets_only')
                self.assertEqual(result['Native_calls'], 0)
                self.assertEqual(result['controller_process_memory_bytes'], 12*1024**3)

    def test_missing_trace_rejected_before_Native(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/'case'
            shutil.copytree(self.cases[0], target)
            (target/'Linux-enabled-input0.csv').unlink()
            with self.assertRaisesRegex(ValueError, 'inhibition_reference_trace_missing'):
                windows_control_assets(self.requests[0], target)

    def test_other_actual_case_trace_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/'case'
            shutil.copytree(self.cases[0], target)
            shutil.copyfile(self.cases[1]/'Linux-enabled-input0.csv', target/'Linux-enabled-input0.csv')
            with self.assertRaisesRegex(ValueError, 'inhibition_reference_trace_changed'):
                windows_control_assets(self.requests[0], target)

    def test_separate_Linux_and_nested_Windows_memory(self):
        self.assertEqual(controller_process_memory(self.linux), 4*1024**3)
        for request in self.requests:
            self.assertEqual(controller_process_memory(request), 12*1024**3)
        with self.assertRaisesRegex(ValueError, 'inhibition_launch_memory_types'):
            controller_process_memory(dict(self.linux, controller_memory_bytes=True))
