"""Execution boundaries/claim faults; no new model or repeated reader283 tests."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
import shared_m4_runtime_contract as h

tools = Path(os.environ['AXONE_SHARED_M4_TOOLS'])
spec = importlib.util.spec_from_file_location('shared_m4_reader_entry_for_checks', tools / 'Run-Server15SharedM4Reader.py')
reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)


class SharedM4Runtime(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.recipe = h.read(os.environ['AXONE_SHARED_M4_RECIPE'])
    def setUp(self):
        self.value = copy.deepcopy(self.recipe); self.identity = h.ids()[0]
        self.temp = tempfile.TemporaryDirectory(); self.registry = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
    def select(self, **kw):
        return h.selection(self.value, wall_seconds=kw.get('wall', 86400), memory_bytes=h.NATIVE_MEMORY,
            partition='all', case_id=kw.get('case', h.native_id(self.identity)))
    def acquire(self): return h.acquire_claim(self.value, self.identity, self.registry)
    def consume(self, output=None):
        return h.consume_primary(self.value, self.identity,
            self.registry / 'NativeChecks' / (output or h.claim_value(self.value, self.identity)['attempt_id']),
            self.registry, data_root=self.registry)
    def test_exact_one_of_all_eighty(self): self.assertEqual(self.select(), self.identity)
    def test_all_eighty_cannot_be_one_job(self):
        with self.assertRaises(ValueError): self.select(case=None)
    def test_per_condition_limit_cannot_be_relaxed(self):
        with self.assertRaises(ValueError): self.select(wall=86401)
    def test_missing_original_condition_is_rejected(self):
        self.value['expected_test_ids'].pop()
        with self.assertRaises(ValueError): self.select()
    def test_permanent_claim_is_written_exactly(self):
        path = self.acquire(); self.assertEqual(h.read(path), h.claim_value(self.value, self.identity))
        self.assertEqual(h.verify_claim(self.value, self.identity, self.registry), h.record(path))
    def test_duplicate_primary_claim_cannot_be_reacquired(self):
        self.acquire()
        with self.assertRaises(FileExistsError): self.acquire()
    def test_modified_claim_cannot_authorize_native(self):
        path = self.acquire(); value = h.read(path); value['automatic_native_retry'] = True
        path.write_text(json.dumps(value))
        with self.assertRaises(ValueError): self.consume()
    def test_a_consumption_cannot_start_native_twice(self):
        self.acquire(); self.consume()
        with self.assertRaises(FileExistsError): self.consume()
    def test_another_gate_cannot_reuse_consumption(self):
        path = self.acquire(); self.consume(); consumed = path.with_name('native-start-authorized.json')
        value = h.read(consumed); value['gate_pid'] += 1; consumed.write_text(json.dumps(value))
        with self.assertRaises(ValueError): h.verify_claim(self.value, self.identity, self.registry)
    def test_another_output_cannot_borrow_claim(self):
        self.acquire()
        with self.assertRaises(ValueError): self.consume(output='another-attempt')
    def test_gate_advertises_original_eighty_without_changing_old_counts(self):
        spec = importlib.util.spec_from_file_location('shared_m4_gate_for_checks', tools / 'Run-Server15NativeGate.py')
        gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
        self.assertEqual(gate.declared_tests(self.value, '', 'all'), [h.native_id(i) for i in h.ids()])
        self.assertEqual(gate.OBSERVATION_COUNTS['axone_bank_feedback_targeted_contract'], 13)
        self.assertEqual(gate.OBSERVATION_COUNTS['axone_shared_training_foundations_contract'], 216)
        self.assertEqual(gate.OBSERVATION_COUNTS['axone_interleaved_foundations_contract'], 195)
    def native_job(self):
        entry = self.registry / 'gate.py'; entry.write_bytes(b'published gate')
        job = dict(execution='completed', validity='valid', returncode=0, all_processes_closed=True,
                   descendants_terminated=False, job_name='same-job', process_times=dict(creation_filetime='1234'))
        request = dict(entry=dict(path=str(entry), size=entry.stat().st_size, sha256=h.raw_record(entry)['sha256']),
            arguments=['original'], memory_bytes=h.OUTER_MEMORY, maximum_processes=32, maximum_wall_seconds=87000,
            job_name='same-job')
        process = dict(pid=77, job_name='same-job', creation_filetime='1234')
        return entry, job, request, process
    def check_native(self, entry, job, request, process):
        return reader.validate_owned_native(job, request, process, entry=entry, arguments=['original'], gate_pid=77)
    def test_reader_requires_closed_successful_original_job(self):
        entry, job, request, process = self.native_job(); self.check_native(entry, job, request, process)
        job['all_processes_closed'] = False
        with self.assertRaises(ValueError): self.check_native(entry, job, request, process)
    def test_negative_native_cannot_be_promoted_by_reader(self):
        entry, job, request, process = self.native_job(); job['returncode'] = 1
        with self.assertRaises(ValueError): self.check_native(entry, job, request, process)
    def test_reader_rejects_another_native_gate_identity(self):
        entry, job, request, process = self.native_job(); process['pid'] += 1
        with self.assertRaises(ValueError): self.check_native(entry, job, request, process)
    def test_reader_rejects_changed_native_arguments(self):
        entry, job, request, process = self.native_job(); request['arguments'] = ['replacement']
        with self.assertRaises(ValueError): self.check_native(entry, job, request, process)
    def test_reader_rejects_changed_outer_limits(self):
        entry, job, request, process = self.native_job(); request['maximum_wall_seconds'] += 1
        with self.assertRaises(ValueError): self.check_native(entry, job, request, process)


if __name__ == '__main__': unittest.main()
