"""Production cohort admission across two real filesystems, without Native."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from ..parallel_output_budget import ParallelOutputBudget
from ..resource_reservations import Reservations, ReservationError

GIB = 1024**3
MIB = 1024**2
USAGE = 'Scripts.StructTrain.TimeLearner.parallel_output_budget.shutil.disk_usage'


@unittest.skipUnless(os.name == 'posix' and Path('/proc/self/stat').exists(), 'Linux identity required')
class ParallelOutputBudgetTest(unittest.TestCase):
    def setUp(self):
        local = tempfile.TemporaryDirectory(prefix='timelearner-cohort-output-')
        self.addCleanup(local.cleanup)
        self.base = Path(local.name)
        (self.base/'readbacks').mkdir()
        if not Path('/dev/shm').is_dir() or Path('/dev/shm').stat().st_dev == self.base.stat().st_dev:
            self.skipTest('two real filesystems required')
        other = tempfile.TemporaryDirectory(prefix='timelearner-cohort-volume-', dir='/dev/shm')
        self.addCleanup(other.cleanup)
        self.other = Path(other.name)
        self.registry = 'resource-reservations-output.sqlite3'
        self.volume = Reservations(self.base/self.registry, capacity=dict(disk_bytes=8*MIB), disk_root=self.other)

    def request(self, **changes):
        value = dict(schema_version=4, job_id='cohort', output_root=str(self.other),
            output_registry=self.registry, controller_disk_bytes=MIB, minimum_controller_free_bytes=2*GIB,
            minimum_output_free_bytes=8*GIB, maximum_output_bytes=4*MIB)
        value.update(changes)
        return value

    def usage(self, local_free, output_free):
        def result(path):
            return shutil._ntuple_diskusage(20*GIB, 0, local_free if Path(path) == self.base else output_free)
        return result

    def test_external_volume_keeps_full_host_slot_memory_and_separate_disk_demand(self):
        budget = ParallelOutputBudget(self.request(), self.base)
        host = Reservations(self.base/'main.sqlite3', capacity=dict(slots=1, memory_bytes=16*GIB, disk_bytes=8*MIB))
        before = dict(host.metadata)
        lease = host.reserve('cohort', [dict(path=str(budget.meta), access='write')],
            demands=dict(slots=1, memory_bytes=14*GIB, disk_bytes=budget.main_disk_bytes))
        budget.reserve_volume()
        self.assertEqual(host.inspect()['reserved'], dict(slots=1, memory_bytes=14*GIB, disk_bytes=MIB))
        self.assertEqual(self.volume.inspect()['reserved'], dict(disk_bytes=4*MIB))
        self.assertEqual(Reservations.open_existing(self.base/'main.sqlite3').metadata, before)
        with self.assertRaisesRegex(ReservationError, 'capacity_exhausted'):
            host.reserve('legacy', [dict(path=str(self.base/'elsewhere'), access='write')],
                demands=dict(slots=1, memory_bytes=GIB, disk_bytes=MIB))
        budget.heartbeat(); budget.release(); host.release(lease['token'], note='No process started in fixture')
        self.assertFalse(any(host.inspect()['reserved'].values()))
        self.assertEqual(self.volume.inspect()['reserved'], dict(disk_bytes=0))

    def test_each_filesystem_floor_and_full_queue_reserve_are_checked(self):
        budget = ParallelOutputBudget(self.request(), self.base)
        with patch(USAGE, side_effect=self.usage(2*GIB+MIB, 8*GIB+4*MIB)):
            budget.admit()
        for a,b in [(2*GIB+MIB-1, 8*GIB+4*MIB), (2*GIB+MIB, 8*GIB+4*MIB-1)]:
            with self.subTest(local=a, output=b), patch(USAGE, side_effect=self.usage(a,b)):
                with self.assertRaisesRegex(ValueError, 'disk_admission'): budget.admit()
        for a,b in [(2*GIB-1,9*GIB), (3*GIB,8*GIB-1)]:
            with self.subTest(local=a, output=b), patch(USAGE, side_effect=self.usage(a,b)):
                with self.assertRaisesRegex(ValueError, 'disk_floor'): budget.guard()

    def test_same_volume_charges_both_directories_and_both_free_space_floors(self):
        parent = self.base/'outputs'; parent.mkdir()
        budget = ParallelOutputBudget(self.request(output_root=str(parent), output_registry=None), self.base)
        self.assertEqual(budget.main_disk_bytes, 5*MIB)
        with patch(USAGE, side_effect=self.usage(8*GIB+5*MIB, 8*GIB+5*MIB)):
            budget.admit()
        with patch(USAGE, side_effect=self.usage(8*GIB+5*MIB-1, 8*GIB+5*MIB-1)):
            with self.assertRaisesRegex(ValueError, 'disk_admission'): budget.admit()

    def test_metadata_and_outputs_have_independent_retained_size_limits(self):
        budget = ParallelOutputBudget(self.request(), self.base)
        budget.meta.mkdir(); budget.output.mkdir()
        with patch(USAGE, side_effect=self.usage(3*GIB, 9*GIB)):
            budget.guard()
            (budget.meta/'overflow').write_bytes(b'x'*(MIB+1))
            with self.assertRaisesRegex(ValueError, 'metadata_limit'): budget.guard()
            (budget.meta/'overflow').unlink()
            (budget.output/'retained-case').write_bytes(b'x'*(4*MIB+1))
            with self.assertRaisesRegex(ValueError, 'campaign_limit'): budget.guard()

    def test_wrong_volume_alias_and_missing_or_cpu_registry_are_refused(self):
        alias = self.base/'alias'; alias.symlink_to(self.other, target_is_directory=True)
        for changes in (dict(output_root=str(alias)), dict(output_registry=None),
                        dict(output_registry='../elsewhere.sqlite3'), dict(minimum_free_bytes=32*GIB)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                ParallelOutputBudget(self.request(**changes), self.base)
        q = self.request(output_registry='resource-reservations-missing.sqlite3')
        with self.assertRaises(ReservationError): ParallelOutputBudget(q, self.base).reserve_volume()
        Reservations(self.base/'resource-reservations-cpu.sqlite3', capacity=dict(slots=1, memory_bytes=GIB, disk_bytes=MIB))
        q = self.request(output_registry='resource-reservations-cpu.sqlite3')
        with self.assertRaisesRegex(ValueError, 'volume_policy_scope'):
            ParallelOutputBudget(q, self.base).reserve_volume()

    def test_volume_capacity_failure_does_not_change_its_existing_policy(self):
        before = dict(self.volume.metadata)
        budget = ParallelOutputBudget(self.request(maximum_output_bytes=9*MIB), self.base)
        with self.assertRaisesRegex(ReservationError, 'capacity_exhausted'): budget.reserve_volume()
        self.assertEqual(self.volume.inspect()['reserved'], dict(disk_bytes=0))
        self.assertEqual(Reservations.open_existing(self.base/self.registry).metadata, before)

    def test_legacy_request_uses_exact_old_directory_and_refuses_new_field_overrides(self):
        for version in (1, 2, 3):
            q = dict(schema_version=version, job_id='old', maximum_output_bytes=4*MIB, minimum_free_bytes=32*GIB)
            b = ParallelOutputBudget(q, self.base)
            self.assertEqual(b.output, self.base/'readbacks/old')
            self.assertEqual(b.main_disk_bytes, 4*MIB)
            self.assertFalse(b.separate)
            with self.assertRaisesRegex(ValueError, 'legacy_override'):
                ParallelOutputBudget(dict(q, output_root=str(self.other)), self.base)
