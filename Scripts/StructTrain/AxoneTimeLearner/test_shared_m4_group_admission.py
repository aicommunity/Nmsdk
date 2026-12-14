"""Twelve metadata faults plus three real Windows Job fixtures; no model run."""
import copy
import hashlib
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
import shared_m4_runtime_contract as h
import shared_m4_group_admission as g
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation, load, record, write
from Scripts.StructTrain.AxoneTimeLearner.windows_group_coordinator import GroupRun

GIB = 1024**3
MIB = 1024**2


class SharedM4Group(unittest.TestCase):
    def setUp(self):
        prefix = Path(os.environ['AXONE_SHARED_M4_GROUP_FIXTURES'])
        self.root = prefix / hashlib.sha256(self._testMethodName.encode()).hexdigest()[:12]; self.root.mkdir()
        self.source = self.root / 'fake-sdk'; self.source.mkdir(); self.data = self.root / 'data'; self.data.mkdir()
        self.prepared = h.read(os.environ['AXONE_SHARED_M4_RECIPE'])
        self.recipe = copy.deepcopy(self.prepared)
        self.recipe.update(runtime_execution_allowed=True, verified_control=dict(explicitly_fake_control=True))
        self.protocol = self.root / 'external-recipe.json'; write(self.protocol, self.recipe)
        self.probe = Path(__file__).with_name('shared_m4_group_probe.py').resolve(strict=True)
        self.specs = {}; self.bindings = {}; self.tickets = {}
        for name, value in (('gate_entry', lambda: self.probe),
                            ('binding_valid', lambda *args: dict(explicitly_fake_physical_binding=True)),
                            ('attach_primary', lambda *args: None)):
            scoped = patch.object(g, name, value); scoped.start(); self.addCleanup(scoped.stop)
    def inputs(self, count=1):
        workers = []
        for ordinal, identity in enumerate(h.ids()[:count]):
            runtime = h.slot_runtime(self.data, identity); runtime.mkdir(parents=True)
            (runtime / 'Test_PulseLib_StorageComponents.exe').write_bytes(b'explicitly fake PE metadata; never executed')
            (runtime / 'NeuroModelerConsole.ini').write_bytes(b'[General]\nfixture_only=1\n')
            item = dict(source_root=str(self.source), source_root_commit=h.COMPILED_ROOT, data_root=str(self.data),
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154', runtime=str(runtime), protocol=str(self.protocol),
                test_id=h.native_id(identity), output=str(self.data / 'NativeChecks' / h.claim_value(self.recipe, identity)['attempt_id']),
                memory_bytes=h.NATIVE_MEMORY, wall_seconds=86400)
            self.specs[identity] = item; self.bindings[identity] = dict(explicitly_fake_binding=True)
            workers.append(dict(case_id=identity, python=str(Path(sys.executable).resolve()), entry=str(self.probe),
                arguments=g.native_arguments(item, ordinal), memory_bytes=h.OUTER_MEMORY, maximum_processes=32,
                maximum_wall_seconds=87000))
        return workers
    def manifest(self, workers):
        return dict(workers=[dict(w, entry=record(Path(w['entry']))) for w in workers])
    def validate(self, workers): g.specifications_valid(self.specs, self.manifest(workers))
    def test_exact_single_slot_with_external_metadata_recipe(self): self.validate(self.inputs())
    def test_ten_distinct_slots_use_the_declared_resources(self): self.validate(self.inputs(10))
    def test_unqualified_prepared_recipe_cannot_admit_a_group(self):
        workers = self.inputs(); write(self.protocol, self.prepared, replace=True)
        with self.assertRaises(ValueError): self.validate(workers)
    def test_prepared_recipe_cannot_admit_any_model(self):
        with self.assertRaisesRegex(ValueError, 'physical_control_required'):
            h.admit_runtime(self.prepared, 'unused', 'unused', data='unused', runtime='unused', cache='unused',
                wall_seconds=86400, memory_bytes=h.NATIVE_MEMORY, partition='all', case_id=h.native_id(h.ids()[0]))
    def test_two_slots_cannot_share_a_runtime(self):
        workers = self.inputs(2); self.specs[h.ids()[1]]['runtime'] = self.specs[h.ids()[0]]['runtime']
        with self.assertRaises(ValueError): self.validate(workers)
    def test_mixed_source_roots_are_refused(self):
        workers = self.inputs(2); other = self.root / 'other-sdk'; other.mkdir(); self.specs[h.ids()[1]]['source_root'] = str(other)
        with self.assertRaises(ValueError): self.validate(workers)
    def test_legacy_eight_gib_profile_is_not_silently_admitted(self):
        workers = self.inputs(); self.specs[h.ids()[0]]['memory_bytes'] = 8*GIB
        with self.assertRaises(ValueError): self.validate(workers)
    def test_different_outer_memory_is_rejected(self):
        workers = self.inputs(); workers[0]['memory_bytes'] += MIB
        with self.assertRaises(ValueError): self.validate(workers)
    def test_entry_of_another_program_is_rejected(self):
        workers = self.inputs(); manifest = self.manifest(workers); manifest['workers'][0]['entry']['sha256'] = '0'*64
        with self.assertRaises(ValueError): g.specifications_valid(self.specs, manifest)
    def test_changed_native_arguments_are_rejected(self):
        workers = self.inputs(); workers[0]['arguments'][-1] = '../native-1.json'
        with self.assertRaises(ValueError): self.validate(workers)
    def test_test_of_another_condition_is_rejected(self):
        workers = self.inputs(); self.specs[h.ids()[0]]['test_id'] = h.native_id(h.ids()[1])
        with self.assertRaises(ValueError): self.validate(workers)
    def test_unknown_condition_cannot_be_a_slot(self):
        workers = self.inputs(); workers[0]['case_id'] = 'another_case'
        with self.assertRaises(ValueError): self.validate(workers)
    def registry(self):
        return GroupReservation.create(self.root / 'registry', self.root / 'private-fixture.lock',
            disk_capacity_bytes=16*MIB, memory_capacity_bytes=13*GIB, coordinator_memory_bytes=512*MIB,
            minimum_free_memory_bytes=4*GIB, minimum_free_disk_bytes=64*GIB, maximum_workers=10)
    def prepare(self, reservation, manifest): self.tickets = g.prepare_tickets(reservation, manifest, self.specs, self.bindings)
    def ready(self, run):
        deadline = time.monotonic()+15
        while not all((w.output/'ready.json').exists() for w in run.workers.values()):
            if any(w.poll() is not None for w in run.workers.values()) or time.monotonic()>deadline:
                self.fail('private Windows fixture did not become ready')
            time.sleep(.02)
    def requested(self, spec):
        return dict(source_root=spec['source_root'], source_root_commit=spec['source_root_commit'], data_root=spec['data_root'],
            archive_id=spec['archive_id'], runtime=spec['runtime'], protocol=spec['protocol'], selected_test_id=spec['test_id'],
            output=spec['output'], memory_bytes=spec['memory_bytes'], wall_seconds=spec['wall_seconds'])
    def test_ten_actual_windows_jobs_have_distinct_verified_slots(self):
        registry = self.registry()
        with registry:
            with GroupRun(registry, self.inputs(10), 8*MIB, before_workers=self.prepare) as run:
                self.ready(run); write(run.directory/'release.json', dict(fixture_only=True)); result = run.wait()
            self.assertTrue(result['all_workers_completed']); self.assertTrue(result['all_owned_worker_jobs_closed'])
            locks = set(); intervals = []
            for identity, worker in run.workers.items():
                probe = load(worker.output/'admission.json'); self.assertTrue(probe['admitted']); self.assertFalse(probe['native_model_executed'])
                self.assertTrue(probe['admission']['caller_kernel_job_membership_verified']); locks.add(probe['admission']['slot_lock'])
                times = result['workers'][identity]['process_times']; intervals.append([int(times[k]) for k in ('creation_filetime','exit_filetime')])
            self.assertEqual(len(locks), 10); self.assertLess(max(v[0] for v in intervals), min(v[1] for v in intervals))
    def test_caller_outside_the_actual_job_cannot_borrow_its_ticket(self):
        registry = self.registry()
        with registry:
            with GroupRun(registry, self.inputs(), 8*MIB, before_workers=self.prepare) as run:
                self.ready(run)
                with self.assertRaisesRegex(RuntimeError, 'caller_not_in_declared_job'):
                    g.admit(self.tickets[h.ids()[0]], **self.requested(self.specs[h.ids()[0]]))
                write(run.directory/'release.json', dict(fixture_only=True)); self.assertTrue(run.wait()['all_workers_completed'])
    def test_runtime_mutation_is_refused_before_any_native_run(self):
        registry = self.registry()
        with registry:
            with GroupRun(registry, self.inputs(), 8*MIB, before_workers=self.prepare) as run:
                self.ready(run); (Path(self.specs[h.ids()[0]]['runtime'])/'Test_PulseLib_StorageComponents.exe').write_bytes(b'changed fake metadata')
                write(run.directory/'release.json', dict(fixture_only=True)); result = run.wait()
            self.assertFalse(result['all_workers_completed']); self.assertTrue(result['all_owned_worker_jobs_closed'])
            self.assertEqual(load(next(iter(run.workers.values())).output/'admission.json')['error'], 'native_group_runtime_changed')


if __name__ == '__main__': unittest.main()
