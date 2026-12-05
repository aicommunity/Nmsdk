"""Server-only start guards; isolated metadata never admits actual Native work."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import tempfile
import unittest


class PostAdmission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def setUp(self):
        path=Path(__file__).with_name('Run-Server15P6PostAdmissionControl.py')
        spec=importlib.util.spec_from_file_location('post_admission_guard',path)
        self.p=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.p)
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.p.CTL=Path(t.name)/'Control';self.p.DATA=Path(t.name)/'Data';(self.p.DATA/'Locks').mkdir(parents=True)
        self.state=dict(kind='axone_p6_after_build_admission_controller',root_commit=self.p.ROOT,
            producer_root=self.p.ADMISSION_PRODUCER,finished=True,complete=True,native_checks_passed=25,
            phase='25_cpp_admission_complete_main_p6_pending')
        self.job=json.loads(Path(r'C:\Projects\nmsdk-axone-control\p6-binding-prototype-199-01\owned-worker.json').read_bytes())
        self.prepared=json.loads(Path(r'C:\Projects\nmsdk-axone-control\p6-binding-prototype-199-01\source-after.json').read_bytes())

    def write(self,name,value):
        path=self.p.CTL/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value));return path

    def all(self):
        self.write('p6-after-build-197-02/controller/result.json',self.state)
        self.write('p6-admission-197-source-02/controller-owned-worker.json',self.job)
        self.write('p6-binding-prototype-199-01/source-after.json',self.prepared)
        self.write('p6-binding-prototype-199-01/owned-worker.json',self.job)

    def test_missing_and_partial_status_keep_waiting(self):
        self.assertFalse(self.p.admission_ready())
        self.write('p6-after-build-197-02/controller/result.json',{}).write_text('{')
        self.assertFalse(self.p.admission_ready())

    def test_live_admission_cannot_start_controls(self):
        self.state['finished']=False;self.all();self.assertFalse(self.p.admission_ready())

    def test_failed_or_partial_admission_is_refused(self):
        for edit in ({'complete':False},{'native_checks_passed':17},{'phase':'native_25_admission'}):
            original=deepcopy(self.state);self.state.update(edit);self.all()
            with self.assertRaisesRegex(RuntimeError,'admission_failed_no_control'):self.p.admission_ready()
            self.state=original

    def test_another_sdk_or_admission_producer_is_refused(self):
        for field in ('root_commit','producer_root'):
            original=deepcopy(self.state);self.state[field]='f'*40;self.all()
            with self.assertRaisesRegex(RuntimeError,'exact_admission_controller'):self.p.admission_ready()
            self.state=original

    def test_actual_natural_preparation_supports_metadata_component(self):
        self.all();self.assertTrue(self.p.admission_ready())

    def test_owner_job_must_be_closed_and_not_forced(self):
        for edit in ({'all_processes_closed':False},{'descendants_terminated':True},{'returncode':1}):
            original=deepcopy(self.job);self.job.update(edit);self.all()
            with self.assertRaisesRegex(RuntimeError,'natural_owned_job'):self.p.admission_ready()
            self.job=original

    def test_prototype_root_and_cpp_identity_are_required(self):
        self.prepared['cpp_and_production_libraries_unchanged']=False;self.all()
        with self.assertRaisesRegex(RuntimeError,'prepared_prototype'):self.p.admission_ready()
        self.prepared['cpp_and_production_libraries_unchanged']=True
        self.prepared['source_closure']['root']['head']='f'*40;self.all()
        with self.assertRaisesRegex(RuntimeError,'prepared_prototype'):self.p.admission_ready()

    def test_live_group_marker_prevents_controls(self):
        self.all();(self.p.DATA/'Locks/native-worker.lock.group-active.json').write_text('{}')
        self.assertFalse(self.p.admission_ready())

    def test_explicit_new_admission_keeps_its_actual_producer_and_job(self):
        self.all();self.state['producer_root']='f'*40
        controller=self.write('new-admission/controller/result.json',self.state)
        job=self.write('new-admission/owner.json',self.job)
        self.assertTrue(self.p.admission_ready(controller,job,'f'*40))
        with self.assertRaisesRegex(RuntimeError,'exact_admission_controller'):
            self.p.admission_ready(controller,job,self.p.ADMISSION_PRODUCER)

    def test_explicit_admission_cannot_borrow_a_failed_owner(self):
        self.all();controller=self.write('new-admission/controller/result.json',self.state)
        job=self.write('new-admission/owner.json',dict(self.job,returncode=1))
        with self.assertRaisesRegex(RuntimeError,'natural_owned_job'):
            self.p.admission_ready(controller,job,self.p.ADMISSION_PRODUCER)

    def prestart(self):
        value=json.loads(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Experiments\native-group-control-3b311fbe-execution-01\result.json').read_bytes())
        path=self.p.DATA/'Experiments/native-group-control-3b311fbe-execution-01';path.mkdir(parents=True)
        (path/'result.json').write_text(json.dumps(value));return path,value

    def test_actual_prestart_disk_refusal_allows_only_a_fresh_second_execution(self):
        self.prestart();self.assertIsNone(self.p.prestart_second_execution(self.p.DATA))

    def test_started_native_cannot_be_repeated_under_second_execution(self):
        self.prestart();path=self.p.DATA/'NativeChecks/ngc-3b311fbe-s0-01';path.mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeError,'no_prior_control_native'):
            self.p.prestart_second_execution(self.p.DATA)

    def test_another_failure_or_extra_control_output_is_not_prestart(self):
        path,value=self.prestart();(path/'other.json').write_text('{}')
        with self.assertRaisesRegex(RuntimeError,'finite_prestart_disk'):self.p.prestart_second_execution(self.p.DATA)
        (path/'other.json').unlink();value['error']='different failure';(path/'result.json').write_text(json.dumps(value))
        with self.assertRaisesRegex(RuntimeError,'finite_prestart_disk'):self.p.prestart_second_execution(self.p.DATA)


if __name__=='__main__':unittest.main()
