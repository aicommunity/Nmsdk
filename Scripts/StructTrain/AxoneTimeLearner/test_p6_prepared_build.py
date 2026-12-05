"""Server-only start guards for the real build waiter; no compiler or model starts."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import tempfile
import unittest


def load():
    path=Path(__file__).with_name('Run-Server15P6PreparedBuild.py')
    spec=importlib.util.spec_from_file_location('prepared_build_under_test',path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


class PreparedBuildGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.module=load();self.module.CTL=Path(self.temporary.name)/'Control';self.module.DATA=Path(self.temporary.name)/'Data'
        self.module.CTL.mkdir();(self.module.DATA/'Locks').mkdir(parents=True)
        # A captured real closed P4 controller supplies the actual worker schema.
        self.original=json.loads(Path(r'C:\Projects\nmsdk-axone-control\p4-last-four-195-h16-native-01\controller\result.json').read_bytes())
        self.assertTrue(self.original['finished']);self.assertTrue(self.original['complete'])

    def write(self,ordinal,mutate=None):
        value=deepcopy(self.original);value['group']=ordinal
        if mutate:mutate(value)
        folder=self.module.CTL/f'p4-last-four-195-h{ordinal}-native-01/controller';folder.mkdir(parents=True)
        (folder/'result.json').write_text(json.dumps(value))

    def test_missing_and_live_controllers_cannot_start_build(self):
        self.assertFalse(self.module.p4_closed())
        self.write(16,lambda v:v.update(finished=False));self.assertFalse(self.module.p4_closed())

    def test_four_closed_groups_allow_build_only_without_active_marker(self):
        for i in (16,17,18,19):self.write(i)
        self.assertTrue(self.module.p4_closed())
        (self.module.DATA/'Locks/native-worker.lock.group-active.json').write_text('{}')
        self.assertFalse(self.module.p4_closed())

    def test_transient_partial_json_is_not_terminal_closure(self):
        folder=self.module.CTL/'p4-last-four-195-h16-native-01/controller';folder.mkdir(parents=True)
        (folder/'result.json').write_text('{')
        self.assertFalse(self.module.p4_closed())

    def test_failed_closed_controller_does_not_authorize_build(self):
        self.write(16,lambda v:v.update(complete=False))
        with self.assertRaisesRegex(RuntimeError,'failed_no_build'):self.module.p4_closed()

    def test_forced_or_unknown_job_closure_does_not_authorize_build(self):
        self.write(16,lambda v:v['native_group_owned_job'].update(descendants_terminated=True))
        with self.assertRaisesRegex(RuntimeError,'not_naturally_closed'):self.module.p4_closed()

    def test_another_group_cannot_replace_the_declared_controller(self):
        self.write(16,lambda v:v.update(group=17))
        with self.assertRaisesRegex(RuntimeError,'scope_changed'):self.module.p4_closed()


if __name__=='__main__':unittest.main()
