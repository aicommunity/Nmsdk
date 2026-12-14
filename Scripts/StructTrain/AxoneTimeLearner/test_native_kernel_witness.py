"""Identity counterexamples and exact handle rights; no native model is created."""
import copy
import unittest

from native_kernel_witness import ReadOnlyProcess,READ_ONLY_PROCESS_ACCESS,match_observation,witness


def fixture():
    observed=dict(pid=123,executable=r'E:\runtime\Native.exe',creation_filetime='134412400000000000',
        observed_from_live_kernel_handle=True,requested_access=READ_ONLY_PROCESS_ACCESS,process_owned_by_observer=False)
    declared=dict(pid=123,executable=observed['executable'],creation_filetime=observed['creation_filetime'],
        runtime_fingerprint='a'*64,suspended_until_limits_applied=True,job_name='Local\\TimeLearner-fixture')
    runtime=dict(executable=dict(path=observed['executable']),runtime_fingerprint='a'*64)
    return observed,declared,runtime


class FakeWindows:
    def __init__(self):
        self.alive=True;self.closed=[];self.row={k:v for k,v in fixture()[0].items() if k in ('executable','creation_filetime')}
    def running(self,_):return self.alive
    def identity(self,_):return dict(self.row)
    def close(self,handle):self.closed.append(handle)
    def wait(self,_,milliseconds):return 258 if self.alive else 0


class NativeKernelWitnessTests(unittest.TestCase):
    def test_exact_handle_access_and_natural_close(self):
        api=FakeWindows();calls=[]
        def opener(*args):calls.append(args);return 77
        with ReadOnlyProcess(123,api=api,opener=opener) as process:
            one=process.sample();two=process.sample()
            self.assertEqual(one,two);self.assertFalse(process.wait(0))
        self.assertEqual(calls,[(0x101000,False,123)])
        self.assertEqual(api.closed,[77]);self.assertIsNone(process.handle)

    def test_exception_still_closes_only_observer_handle(self):
        api=FakeWindows()
        with self.assertRaises(RuntimeError):
            with ReadOnlyProcess(123,api=api,opener=lambda *_:77):raise RuntimeError('fixture')
        self.assertEqual(api.closed,[77])

    def test_pid_reuse_wrong_executable_and_runtime_are_rejected(self):
        for key,value in (('pid',124),('creation_filetime','134412400000000001'),('executable',r'E:\other.exe')):
            observed,declared,runtime=fixture();observed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):match_observation(observed,declared,runtime)
        observed,declared,runtime=fixture();declared['runtime_fingerprint']='b'*64
        with self.assertRaises(ValueError):match_observation(observed,declared,runtime)

    def test_closed_process_before_or_during_sample_is_not_live_evidence(self):
        api=FakeWindows();api.alive=False
        with ReadOnlyProcess(123,api=api,opener=lambda *_:77) as process:
            with self.assertRaises(ValueError):process.sample()
        api=FakeWindows()
        def closing_identity(_):api.alive=False;return dict(api.row)
        api.identity=closing_identity
        with ReadOnlyProcess(123,api=api,opener=lambda *_:77) as process:
            with self.assertRaises(ValueError):process.sample()

    def test_retained_handle_identity_change_is_rejected(self):
        api=FakeWindows()
        with ReadOnlyProcess(123,api=api,opener=lambda *_:77) as process:
            process.sample();api.row['creation_filetime']='134412400000000001'
            with self.assertRaises(ValueError):process.sample()

    def test_extra_access_or_inferred_identity_never_becomes_witness(self):
        for key,value in (('requested_access',0x1fffff),('observed_from_live_kernel_handle',False),
                          ('process_owned_by_observer',True),('creation_filetime',None)):
            observed,declared,runtime=fixture();observed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):match_observation(observed,declared,runtime)

    def test_missing_limits_or_foreign_job_context_rejected(self):
        for key,value in (('suspended_until_limits_applied',False),('job_name','another-job')):
            observed,declared,runtime=fixture();declared[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):match_observation(observed,declared,runtime)

    def test_witness_keeps_scope_and_exact_independent_identity(self):
        observed,declared,runtime=fixture()
        value=witness(observed,declared,runtime,attempt_id='fixture',identity_record=dict(bytes=1,sha256='b'*64),
                      observer_record=dict(bytes=2,sha256='c'*64))
        self.assertEqual(value['pid'],123);self.assertTrue(value['observed_from_live_kernel_handle'])
        self.assertFalse(value['native_job_membership_independently_queried'])
        self.assertFalse(value['models_executed_by_observer']);self.assertFalse(value['full_P8_accepted'])
