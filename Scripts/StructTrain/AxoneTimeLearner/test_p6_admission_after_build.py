"""Server-only filesystem guards; these checks never run the compiler or Native."""
import importlib.util
import json
from pathlib import Path
import socket
import tempfile
import unittest


class AdmissionAfterBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper() != 'AQUA3060':
            raise RuntimeError('server15_only')

    def setUp(self):
        path = Path(__file__).with_name('Run-Server15P6AdmissionAfterBuild.py')
        spec = importlib.util.spec_from_file_location('p6_admission_waiter', path)
        self.p = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.p)
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.p.CTL = Path(temp.name)/'Control'; self.p.DATA = Path(temp.name)/'Data'
        (self.p.DATA/'Locks').mkdir(parents=True)
        self.controller = dict(kind='axone_prepared_p6_build_controller', root_commit=self.p.ROOT,
             producer_root=self.p.BUILDER, finished=True, complete=True, build_returncode=0,
             phase='sdk_built_25_cpp_admission_pending')
        self.job = dict(execution='completed', validity='valid', returncode=0,
                        all_processes_closed=True, descendants_terminated=False)
        self.build = dict(kind='axone_retained_p6_sdk_stage', stage='Build', root_commit=self.p.ROOT,
                          finished=True, complete=True, full_sdk_compiled=True, error=None)

    def write(self, name, value):
        path = self.p.CTL/name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value)); return path

    def all(self):
        self.write('p6-prepared-build-196-01/controller/result.json', self.controller)
        self.write('p6-prepared-build-196-01/owned-worker.json', self.job)
        self.write('p6-retained-build-3b311fbe-01/state.json', self.build)

    def test_waits_for_missing_and_partial_controller(self):
        self.assertFalse(self.p.build_ready())
        self.write('p6-prepared-build-196-01/controller/result.json', {}).write_text('{')
        self.assertFalse(self.p.build_ready())

    def test_live_builder_is_not_admission(self):
        self.controller.update(finished=False, complete=False, phase='building_prepared_sdk')
        self.all(); self.assertFalse(self.p.build_ready())

    def test_failed_builder_is_terminal_even_without_build_or_job_records(self):
        self.controller['complete'] = False
        self.write('p6-prepared-build-196-01/controller/result.json', self.controller)
        with self.assertRaisesRegex(RuntimeError, 'build_failed_no_admission'): self.p.build_ready()

    def test_exact_naturally_closed_build_allows_next_stage(self):
        self.all(); self.assertTrue(self.p.build_ready())

    def test_does_not_start_before_own_job_record_is_published(self):
        self.write('p6-prepared-build-196-01/controller/result.json', self.controller)
        self.assertFalse(self.p.build_ready())

    def test_forced_or_failed_builder_job_is_refused(self):
        for field, value in [('descendants_terminated', True), ('returncode', 1), ('all_processes_closed', False)]:
            original = self.job.copy(); self.job[field] = value; self.all()
            with self.assertRaisesRegex(RuntimeError, 'builder_job_must_close_naturally'): self.p.build_ready()
            self.job = original

    def test_wrong_builder_or_sdk_is_refused(self):
        for field in ('root_commit', 'producer_root'):
            original = self.controller.copy(); self.controller[field] = 'f'*40; self.all()
            with self.assertRaisesRegex(RuntimeError, 'exact_builder'): self.p.build_ready()
            self.controller = original

    def test_prepare_only_or_new_active_group_cannot_start_admission(self):
        self.build['full_sdk_compiled'] = False; self.all()
        with self.assertRaisesRegex(RuntimeError, 'full_build_proof'): self.p.build_ready()
        self.build['full_sdk_compiled'] = True; self.all()
        (self.p.DATA/'Locks/native-worker.lock.group-active.json').write_text('{}')
        self.assertFalse(self.p.build_ready())


if __name__ == '__main__': unittest.main()
