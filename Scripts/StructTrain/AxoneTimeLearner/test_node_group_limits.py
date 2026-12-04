"""Check real captured .14 limits; tests do not create Native admission."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import unittest

path=Path(__file__).with_name('Finalize-Server15NodeGroupControls.py')
spec=importlib.util.spec_from_file_location('node_group_limits_reader',path)
reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)


class NodeGroupLimits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        root=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');group=root/'Experiments/node-group-2afbe214-n14-01'
        execution=json.loads((group/'result.json').read_bytes());directory=group/'registry/groups'/execution['group_id']
        native=root/'NativeChecks/node-group-2afbe214-n14-p00-01/native-gate/process'
        cls.pairs=[]
        for folder,budget in ((native,1024**3),(directory/'w0',1280*1024**2)):
            before=json.loads((folder/'limits-before-exec.json').read_bytes());after=json.loads((folder/'limits-after.json').read_bytes())
            if not (after['peak_job_memory_bytes']>before['peak_job_memory_bytes']):raise RuntimeError('real_measured_peak_required')
            cls.pairs.append((before,after,budget))

    def test_real_native_and_outer_peaks_are_allowed(self):
        for before,after,budget in self.pairs:self.assertTrue(reader.applied_limits_unchanged(before,after,budget))

    def test_rejects_changed_memory_limit(self):
        before,after,budget=deepcopy(self.pairs[0]);after['memory_bytes']-=1
        self.assertFalse(reader.applied_limits_unchanged(before,after,budget))

    def test_rejects_changed_process_limit(self):
        before,after,budget=deepcopy(self.pairs[0]);after['maximum_processes']=9
        self.assertFalse(reader.applied_limits_unchanged(before,after,budget))

    def test_rejects_changed_limit_flags(self):
        before,after,budget=deepcopy(self.pairs[0]);after['flags']^=8
        self.assertFalse(reader.applied_limits_unchanged(before,after,budget))

    def test_rejects_peak_exceeding_the_applied_limit(self):
        before,after,budget=deepcopy(self.pairs[0]);after['peak_job_memory_bytes']=budget+1
        self.assertFalse(reader.applied_limits_unchanged(before,after,budget))

    def test_rejects_missing_negative_or_boolean_peak(self):
        for value in (None,-1,False):
            before,after,budget=deepcopy(self.pairs[0])
            if value is None:after.pop('peak_job_memory_bytes')
            else:after['peak_job_memory_bytes']=value
            self.assertFalse(reader.applied_limits_unchanged(before,after,budget))


if __name__=='__main__':unittest.main()
