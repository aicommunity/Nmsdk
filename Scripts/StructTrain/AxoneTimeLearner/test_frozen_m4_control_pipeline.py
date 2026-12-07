"""Faults in the new outer-Job contract; old boundary tests are retained."""
from copy import deepcopy
from pathlib import Path
import unittest
import frozen_m4_control_pipeline as p


class FrozenControlPipeline(unittest.TestCase):
    def setUp(self):
        self.owner=p.C/'fixture-only-not-created/result.json';self.root='a'*40
        self.entry=dict(path='fixture-only.py',bytes=100,sha256='b'*64)
        self.actual=dict(executable='python.exe',creation_filetime='1234')
        self.identity=dict(self.actual,pid=11,job_name='Local\\AxoneWorker-00000000-0000-0000-0000-000000000001')
        self.request=dict(memory_bytes=24*1024**3,maximum_processes=64,maximum_wall_seconds=48000,
            entry=deepcopy(self.entry),arguments=['--sequence-owner',str(self.owner),'--expected-sequence-root',self.root],
            parent_pid=22,python=dict(path='python.exe'),job_name=self.identity['job_name'])
        self.limits=dict(flags=0x2000|0x200|0x8,memory_bytes=24*1024**3,maximum_processes=64,peak_job_memory_bytes=1024**2)
    def check(self):p.validate_outer_envelope(self.request,self.identity,self.actual,self.limits,11,22,self.owner,self.root,self.entry)
    def test_exact_bound_outer_job_is_accepted(self):
        self.check();self.actual['executable']='PYTHON.EXE';self.check()
    def test_dynamic_peak_is_observed_without_changing_the_limit(self):
        self.limits['peak_job_memory_bytes']=2*1024**2
        self.check()
    def test_another_pid_cannot_borrow_the_envelope(self):
        self.identity['pid']=12
        with self.assertRaises(ValueError):self.check()
    def test_reused_pid_creation_is_rejected(self):
        self.actual['creation_filetime']='5678'
        with self.assertRaises(ValueError):self.check()
    def test_another_entry_cannot_run_the_pipeline(self):
        self.request['entry']['sha256']='0'*64
        with self.assertRaises(ValueError):self.check()
    def test_changed_sequence_arguments_are_rejected(self):
        self.request['arguments'][-1]='c'*40
        with self.assertRaises(ValueError):self.check()
    def test_unrelated_parent_cannot_supply_the_job(self):
        self.request['parent_pid']=23
        with self.assertRaises(ValueError):self.check()
    def test_actual_kernel_memory_process_or_kill_flags_cannot_change(self):
        for key in ('memory_bytes','maximum_processes','flags'):
            with self.subTest(key=key):
                original=self.limits[key];self.limits[key]=0
                with self.assertRaises(ValueError):self.check()
                self.limits[key]=original
    def test_declared_wall_memory_and_process_budgets_are_exact(self):
        for key in ('maximum_wall_seconds','memory_bytes','maximum_processes'):
            with self.subTest(key=key):
                original=self.request[key];self.request[key]=original//2
                with self.assertRaises(ValueError):self.check()
                self.request[key]=original
    def test_another_job_name_cannot_match_the_worker(self):
        self.identity['job_name']='Local\\AxoneWorker-00000000-0000-0000-0000-000000000002'
        with self.assertRaises(ValueError):self.check()
    def test_configuration_pins_the_accepted_executor_and_outer_limits(self):
        with self.assertRaises(ValueError):p.configuration('develop')
        value=p.configuration(self.root)
        self.assertEqual(value['required_execution_bin_commit'],'c05c71865c86c9f2ff9a67e947d44c0955a22d4b')
        self.assertEqual(value['maximum_pipeline_memory_bytes'],24*1024**3)
        self.assertEqual(value['maximum_pipeline_wall_seconds'],48000)


if __name__=='__main__':unittest.main()
