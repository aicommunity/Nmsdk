"""Existing Linux SQLite pool selection and edit dispatch; no native model runs."""
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from .. import prepared_physical_export as subject
from .. import stock_gen_psi_coordinator as coordinator
from ..native_evidence import EvidenceError
from ..resource_reservations import ReservationError, Reservations

GIB = 1024**3


@unittest.skipUnless(sys.platform == 'linux', 'actual Linux /proc SQLite owner required')
class ExistingPhysicalExportPool(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='timelearner-export-pool-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve(strict=True)
        self.main = self.base/'resource-reservations.sqlite3'
        self.aux = self.base/'resource-reservations-native34-aux.sqlite3'
        self.capacity = dict(slots=1, memory_bytes=10*GIB, disk_bytes=4*GIB)
        Reservations(self.main, capacity=self.capacity)
        Reservations(self.aux, capacity=self.capacity)
        self.resource = self.base/'output';self.resource.mkdir()

    def reserve(self, registry, name, resource=None):
        return registry.reserve(name, [dict(path=str(resource or self.resource), access='write')],
            demands=dict(slots=1, memory_bytes=9*GIB, disk_bytes=256*1024**2))

    def test_default_keeps_main_path_capacity_and_real_nine_GiB_lease(self):
        pool = subject.open_linux_resource_registry(self.base)
        self.assertEqual(pool.path, self.main)
        self.assertEqual(pool.capacity, self.capacity)
        lease = self.reserve(pool, 'default-export')
        try:
            self.assertEqual(lease['demands']['memory_bytes'], 9*GIB)
            self.assertEqual(Reservations.read_snapshot(self.main)['leases'][0]['token'], lease['token'])
            self.assertEqual(Reservations.read_snapshot(self.aux)['leases'], [])
        finally:
            pool.release(lease['token'], note='private metadata test closed')

    def test_aux_lease_uses_real_pool_while_main_slot_remains_occupied(self):
        main = subject.open_linux_resource_registry(self.base)
        main_resource = self.base/'main-output';main_resource.mkdir()
        primary = self.reserve(main, 'main-existing-owner', main_resource)
        aux = subject.open_linux_resource_registry(self.base, self.aux)
        try:
            before = Reservations.read_snapshot(self.main)
            lease = self.reserve(aux, 'aux-export')
            try:
                self.assertEqual(aux.capacity, self.capacity)
                self.assertEqual(lease['demands'], dict(slots=1, memory_bytes=9*GIB, disk_bytes=256*1024**2))
                self.assertEqual(Reservations.read_snapshot(self.main), before)
                self.assertEqual(Reservations.read_snapshot(self.aux)['leases'][0]['token'], lease['token'])
            finally:
                aux.release(lease['token'], note='private aux metadata test closed')
        finally:
            main.release(primary['token'], note='private main metadata test closed')

    def test_insufficient_aux_capacity_does_not_fall_back_to_empty_main(self):
        small = self.base/'resource-reservations-small.sqlite3'
        Reservations(small, capacity=dict(self.capacity, memory_bytes=8*GIB))
        pool = subject.open_linux_resource_registry(self.base, small)
        with self.assertRaisesRegex(ReservationError, 'capacity_exhausted'):
            self.reserve(pool, 'too-large-export')
        self.assertEqual(Reservations.read_snapshot(self.main)['leases'], [])
        self.assertEqual(Reservations.read_snapshot(small)['leases'], [])

    def test_outside_nested_relative_and_broad_names_are_rejected(self):
        for path in (self.base.parent/self.aux.name, self.base/'nested'/self.aux.name,
                     Path(self.aux.name), self.base/'other.sqlite3',
                     self.base/'resource-reservations-.sqlite3', self.base/'resource-reservations.bad.sqlite3'):
            with self.subTest(path=path), self.assertRaisesRegex(EvidenceError, 'registry_scope'):
                subject.open_linux_resource_registry(self.base, path)

    def test_existing_coordinator_suffix_spellings_remain_valid(self):
        for suffix in ('native34-aux', '_aux', '-aux'):
            path = self.base/('resource-reservations-'+suffix+'.sqlite3')
            if not path.exists():Reservations(path, capacity=self.capacity)
            with self.subTest(suffix=suffix):
                self.assertEqual(subject.open_linux_resource_registry(self.base, path).path, path)

    def test_missing_explicit_pool_and_missing_default_are_never_created(self):
        missing = self.base/'resource-reservations-missing.sqlite3'
        with self.assertRaisesRegex(EvidenceError, 'existing_nonalias'):
            subject.open_linux_resource_registry(self.base, missing)
        self.assertFalse(missing.exists())
        fresh = self.base/'fresh';fresh.mkdir()
        with self.assertRaisesRegex(EvidenceError, 'existing_nonalias'):
            subject.open_linux_resource_registry(fresh)
        self.assertEqual(list(fresh.iterdir()), [])

    def test_file_and_parent_symlink_aliases_are_rejected(self):
        alias = self.base/'resource-reservations-alias.sqlite3';alias.symlink_to(self.aux)
        with self.assertRaisesRegex(EvidenceError, 'existing_nonalias'):
            subject.open_linux_resource_registry(self.base, alias)
        parent = self.base/'alias-parent';parent.symlink_to(self.base, target_is_directory=True)
        with self.assertRaisesRegex(EvidenceError, 'base_alias'):
            subject.open_linux_resource_registry(parent, parent/self.aux.name)

    def test_hardlink_alias_is_rejected(self):
        alias = self.base/'resource-reservations-hardlink.sqlite3';os.link(self.aux, alias)
        with self.assertRaisesRegex(EvidenceError, 'file_alias'):
            subject.open_linux_resource_registry(self.base, alias)

    def test_schema1_and_disk_only_schema4_are_not_native_quantity_pools(self):
        legacy = self.base/'resource-reservations-legacy.sqlite3';Reservations(legacy)
        disk = self.base/'resource-reservations-disk.sqlite3'
        Reservations(disk, capacity=dict(disk_bytes=4*GIB), disk_root=self.base)
        for path in (legacy, disk):
            with self.subTest(path=path), self.assertRaisesRegex(EvidenceError, 'quantity_policy'):
                subject.open_linux_resource_registry(self.base, path)
        self.assertEqual(Reservations.read_snapshot(self.main)['leases'], [])

    def test_managed_schema3_is_rejected_without_policy_fallback(self):
        managed = self.base/'resource-reservations-managed.sqlite3'
        Reservations(managed, capacity=dict(self.capacity, tasks=128), managed_units=True)
        with self.assertRaisesRegex(ReservationError, 'managed_policy_mismatch'):
            subject.open_linux_resource_registry(self.base, managed)
        self.assertEqual(Reservations.read_snapshot(self.main)['leases'], [])

class PhysicalExportDispatch(unittest.TestCase):
    def test_cli_execution_passes_explicit_pool_without_adding_plan_fields(self):
        with patch.object(sys, 'argv', ['prepared-export', '--controls', 'controls',
                                      '--resource-registry', '/root/resource-reservations-aux.sqlite3']), \
             patch.object(sys, 'platform', 'linux'), patch.object(subject, 'run') as run:
            subject.main()
        run.assert_called_once_with('controls', resource_registry='/root/resource-reservations-aux.sqlite3')

    def test_coordinator_passes_declared_pool_for_conversion_and_threshold(self):
        class DispatchReached(RuntimeError):
            pass
        with tempfile.TemporaryDirectory(prefix='timelearner-edit-dispatch-') as directory:
            base = Path(directory).resolve(strict=True)
            source = base/'source.json';source.write_text('{}', encoding='utf-8')
            runtime = base/'runtime.json'
            runtime.write_text('{"administrative_dispatch_fixture":true}', encoding='utf-8')
            c = coordinator.Coordinator.__new__(coordinator.Coordinator)
            c.base = base;c.sdk = base;c.metadata = base/'metadata';c.metadata.mkdir()
            c.q = dict(job_id='private-dispatch', resource_registry=str(base/'resource-reservations-aux.sqlite3'),
                       runtime_manifest=coordinator.file_record(runtime))
            c.edit_roots = [];c.guard = Mock();c._wait_capacity = Mock()
            for phase, threshold in (('conversion', None), ('threshold', 101.5)):
                name = c.q['job_id']+'-0-'+phase
                c.metadata_roots = (base/'requests'/name, base/'readbacks'/(name+'-inputs'), base/'readbacks'/name)
                with patch.object(coordinator, '_resident_bytes', return_value=0), \
                     patch.object(subject, 'prepare_conversion') as conversion, \
                     patch.object(subject, 'prepare_threshold') as threshold_prepare, \
                     patch.object(subject, 'run', side_effect=DispatchReached) as run:
                    with self.assertRaises(DispatchReached):
                        c.edit(source, coordinator.CASE_IDS[0], phase, threshold=threshold)
                run.assert_called_once_with(base/'requests'/name, resource_registry=Path(c.q['resource_registry']))
                chosen = conversion if threshold is None else threshold_prepare
                other = threshold_prepare if threshold is None else conversion
                chosen.assert_called_once();other.assert_not_called()
                plan = json.loads(chosen.call_args.args[0].read_bytes())
                self.assertNotIn('resource_registry', plan)
                self.assertEqual(plan['schema_version'], 1)
                if threshold is not None:self.assertEqual(plan['threshold'], threshold)

    def test_cli_rejects_registry_during_preparation_and_on_windows(self):
        commands = [(['--conversion-plan', 'plan.json', '--resource-registry', '/pool.sqlite3'], 'linux'),
                    (['--controls', 'controls', '--destination', 'new', '--resource-registry', '/pool.sqlite3'], 'linux'),
                    (['--controls', 'controls', '--resource-registry', 'C:/pool.sqlite3'], 'win32')]
        for arguments, platform in commands:
            with self.subTest(arguments=arguments), patch.object(sys, 'argv', ['prepared-export', *arguments]), \
                 patch.object(sys, 'platform', platform), patch.object(subject, 'run') as run, \
                 patch.object(subject, 'prepare') as prepare, patch.object(subject, 'prepare_conversion') as conversion:
                with self.assertRaises(SystemExit) as raised:subject.main()
                self.assertEqual(raised.exception.code, 2)
                run.assert_not_called();prepare.assert_not_called();conversion.assert_not_called()


if __name__ == '__main__':
    unittest.main()
