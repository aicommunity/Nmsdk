"""Real separate filesystems, durable reopening, and unchanged worker policy."""
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from ..resource_reservations import Reservations, ReservationError


@unittest.skipUnless(os.name == 'posix' and Path('/proc/self/stat').exists(), 'Linux identity required')
class ExternalDiskReservationsTest(unittest.TestCase):
    def setUp(self):
        self.local = tempfile.TemporaryDirectory()
        self.addCleanup(self.local.cleanup)
        self.root = Path(self.local.name)
        if not Path('/dev/shm').is_dir() or Path('/dev/shm').stat().st_dev == self.root.stat().st_dev:
            self.skipTest('two distinct real filesystems required')
        self.other = tempfile.TemporaryDirectory(prefix='timelearner-disk-budget-',dir='/dev/shm')
        self.addCleanup(self.other.cleanup)
        self.volume = Path(self.other.name)

    def registry(self):
        return Reservations(self.root/'volume.sqlite3',capacity={'disk_bytes':4096},disk_root=self.volume)

    def test_volume_writes_are_charged_to_its_budget_and_database_stays_local(self):
        registry = self.registry()
        lease = registry.reserve('on-volume',[{'path':str(self.volume/'output'),'access':'write'}],
                                 demands={'disk_bytes':3072})
        self.assertEqual(registry.inspect()['reserved'],{'disk_bytes':3072})
        reopened = Reservations.open_existing(self.root/'volume.sqlite3')
        self.assertEqual(reopened.disk_root,self.volume)
        self.assertEqual(reopened.disk_device,self.volume.stat().st_dev)
        self.assertNotEqual(reopened.database_device,reopened.disk_device)
        reopened.heartbeat(lease['token'])
        with self.assertRaisesRegex(ReservationError,'capacity_exhausted'):
            reopened.reserve('too-much',[{'path':str(self.volume/'other'),'access':'write'}],demands={'disk_bytes':2048})
        reopened.release(lease['token'],note='real distinct-volume test closed')
        readonly = Reservations.read_snapshot(self.root/'volume.sqlite3')
        self.assertEqual(readonly['reserved'],{'disk_bytes':0})

    def test_other_filesystem_write_is_refused_but_read_can_be_declared(self):
        registry = self.registry()
        with self.assertRaisesRegex(ReservationError,'filesystem_mismatch'):
            registry.reserve('wrong-disk',[{'path':str(self.root/'output'),'access':'write'}],demands={'disk_bytes':1})
        lease = registry.reserve('read',[{'path':str(self.root),'access':'read'}],demands={'disk_bytes':0})
        registry.release(lease['token'],note='reader closed')

    def test_existing_local_worker_is_not_migrated_and_still_rejects_external_write(self):
        capacity={'slots':1,'memory_bytes':4096,'disk_bytes':8192}
        worker=Reservations(self.root/'worker.sqlite3',capacity=capacity)
        local=worker.reserve('cpu',[{'path':str(self.root/'run'),'access':'write'}],
                             demands={'slots':1,'memory_bytes':2048,'disk_bytes':1024})
        external=self.registry().reserve('volume',[{'path':str(self.volume/'run'),'access':'write'}],demands={'disk_bytes':1024})
        self.assertEqual(worker.schema,'2')
        self.assertEqual(Reservations.open_existing(self.root/'worker.sqlite3').capacity,capacity)
        with self.assertRaisesRegex(ReservationError,'filesystem_mismatch'):
            worker.reserve('wrong',[{'path':str(self.volume/'other'),'access':'write'}],demands={'slots':1,'memory_bytes':0,'disk_bytes':1})
        self.registry().release(external['token'],note='external writer closed')
        worker.release(local['token'],note='local worker closed')

    def test_volume_alias_and_mutated_device_fail_without_rebinding(self):
        alias=self.root/'alias';alias.symlink_to(self.volume,target_is_directory=True)
        with self.assertRaisesRegex(ReservationError,'disk_root_alias'):
            Reservations(self.root/'alias.sqlite3',capacity={'disk_bytes':1},disk_root=alias)
        self.registry()
        with sqlite3.connect(self.root/'volume.sqlite3')as db:
            db.execute("UPDATE metadata SET value='-1' WHERE key='disk_device'")
        with self.assertRaisesRegex(ReservationError,'budget_filesystem_changed'):
            Reservations.open_existing(self.root/'volume.sqlite3')

    def test_disk_policy_does_not_admit_cpu_quantities_or_implicit_managed_units(self):
        with self.assertRaisesRegex(ReservationError,'invalid_reservation_capacity'):
            Reservations(self.root/'wrong.sqlite3',capacity={'slots':1,'memory_bytes':1,'disk_bytes':1},disk_root=self.volume)
        with self.assertRaisesRegex(ReservationError,'external_disk_policy_required'):
            Reservations(self.root/'managed.sqlite3',capacity={'disk_bytes':1},disk_root=self.volume,managed_units=True)
        registry=self.registry()
        with self.assertRaisesRegex(ReservationError,'invalid_reservation_demands'):
            registry.reserve('fake-cpu',[{'path':str(self.volume),'access':'read'}],
                             demands={'slots':1,'memory_bytes':1,'disk_bytes':1})
