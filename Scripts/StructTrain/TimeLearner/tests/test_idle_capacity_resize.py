"""Atomic idle capacity changes, including clients using the old API policy."""
import multiprocessing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, ReservationError


OLD = dict(slots=1, memory_bytes=256*1024**2, disk_bytes=16*1024**2)
NEW = dict(OLD, slots=2)
DEMAND = dict(slots=1, memory_bytes=64*1024**2, disk_bytes=1024**2)


def compete(database, root, action, ready, start, result):
    ledger = Reservations.open_existing(database)
    ready.put(action)
    if not start.wait(10):
        raise RuntimeError('capacity_competitor_not_started')
    try:
        if action == 'resize':
            ledger.resize_idle_capacity(OLD, NEW, reason='concurrent idle policy control')
        else:
            ledger.reserve('competitor', [dict(path=root, access='write')], demands=DEMAND)
        result.put((action, 'accepted'))
    except ReservationError as error:
        result.put((action, str(error)))


class IdleCapacityResize(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.database = self.root/'ledger.sqlite3'
        self.ledger = Reservations(self.database, capacity=OLD)

    def reserve(self, ledger, name):
        return ledger.reserve(name, [dict(path=str(self.root/name), access='write')], demands=DEMAND)

    def test_idle_change_keeps_old_wire_schema_and_history(self):
        first = self.reserve(self.ledger, 'finished')
        self.ledger.release(first['token'], note='completed')
        record = self.ledger.resize_idle_capacity(OLD, NEW, reason='measured independent evaluation capacity')
        reopened = Reservations.open_existing(self.database)
        self.assertEqual(reopened.capacity, NEW)
        view = reopened.inspect()
        self.assertEqual(view['schema_version'], 2)
        self.assertEqual(len(view['leases']), 1)
        self.assertEqual(view['leases'][0]['state'], 'released')
        self.assertEqual(record['before'], OLD)
        with sqlite3.connect(self.database) as connection:
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM capacity_changes').fetchone()[0], 1)
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM metadata').fetchone()[0], 4)

    def test_held_lease_blocks_change_even_with_expired_deadline(self):
        self.reserve(self.ledger, 'held')
        with sqlite3.connect(self.database) as connection:
            connection.execute('UPDATE leases SET deadline=0')
        with self.assertRaisesRegex(ReservationError, 'resize_requires_idle'):
            self.ledger.resize_idle_capacity(OLD, NEW, reason='must retain expired reservation')
        self.assertEqual(Reservations.open_existing(self.database).capacity, OLD)

    def test_old_client_fails_closed_and_new_client_enforces_new_limit(self):
        old_client = Reservations.open_existing(self.database)
        self.ledger.resize_idle_capacity(OLD, NEW, reason='two bounded evaluations')
        with self.assertRaisesRegex(ReservationError, 'ledger_schema_or_worker_changed'):
            self.reserve(old_client, 'stale')
        current = Reservations.open_existing(self.database)
        self.reserve(current, 'first')
        self.reserve(current, 'second')
        with self.assertRaisesRegex(ReservationError, 'capacity_exhausted'):
            self.reserve(current, 'third')

    def test_expected_policy_and_reason_required(self):
        with self.assertRaisesRegex(ReservationError, 'expected_mismatch'):
            self.ledger.resize_idle_capacity(NEW, dict(NEW, slots=3), reason='wrong prior policy')
        with self.assertRaisesRegex(ReservationError, 'resize_reason'):
            self.ledger.resize_idle_capacity(OLD, NEW, reason='')
        self.assertEqual(Reservations.open_existing(self.database).capacity, OLD)

    def test_concurrent_reserve_and_resize_cannot_both_use_old_capacity(self):
        context = multiprocessing.get_context('spawn')
        ready, result, start = context.Queue(), context.Queue(), context.Event()
        processes = [context.Process(target=compete, args=(str(self.database), str(self.root/'owned'),
                     action, ready, start, result)) for action in ('reserve', 'resize')]
        try:
            for process in processes:
                process.start()
            self.assertEqual({ready.get(timeout=10), ready.get(timeout=10)}, {'reserve', 'resize'})
            start.set()
            rows = dict([result.get(timeout=15), result.get(timeout=15)])
            for process in processes:
                process.join(timeout=10)
                self.assertEqual(process.exitcode, 0)
            self.assertEqual(sum(value == 'accepted' for value in rows.values()), 1, rows)
            current = Reservations.open_existing(self.database)
            self.assertEqual(current.capacity, NEW if rows['resize'] == 'accepted' else OLD)
        finally:
            for process in processes:
                if process.is_alive():
                    process.terminate()
                process.join(timeout=5)
            for queue in (ready, result):
                queue.close()
                queue.join_thread()

    def test_idle_external_volume_keeps_device_root_and_old_clients_fail_closed(self):
        database = self.root/'volume.sqlite3'
        old, new = dict(disk_bytes=1024**2), dict(disk_bytes=2*1024**2)
        volume = Reservations(database, capacity=old, disk_root=self.root)
        stale = Reservations.open_existing(database)
        with sqlite3.connect(database) as connection:
            before = dict(connection.execute('SELECT key,value FROM metadata'))
        volume.resize_idle_capacity(old, new, reason='bounded primary export plus restoration')
        current = Reservations.open_existing(database)
        with sqlite3.connect(database) as connection:
            after = dict(connection.execute('SELECT key,value FROM metadata'))
        self.assertEqual({k:v for k,v in before.items() if k != 'capacity'},
                         {k:v for k,v in after.items() if k != 'capacity'})
        self.assertEqual(current.schema, '4')
        self.assertEqual(current.capacity, new)
        with self.assertRaisesRegex(ReservationError, 'ledger_schema_or_worker_changed'):
            stale.reserve('stale', [dict(path=str(self.root/'stale'), access='write')], demands=old)
        first = current.reserve('first', [dict(path=str(self.root/'first'), access='write')], demands=new)
        with self.assertRaisesRegex(ReservationError, 'capacity_exhausted'):
            current.reserve('overflow', [dict(path=str(self.root/'overflow'), access='write')], demands=old)
        current.release(first['token'], note='volume resize test closed')

    def test_external_volume_held_lease_and_host_quantities_are_rejected(self):
        database = self.root/'volume.sqlite3'
        old, new = dict(disk_bytes=1024**2), dict(disk_bytes=2*1024**2)
        volume = Reservations(database, capacity=old, disk_root=self.root)
        volume.reserve('held', [dict(path=str(self.root/'held'), access='write')], demands=old)
        with sqlite3.connect(database) as connection:
            connection.execute('UPDATE leases SET deadline=0')
        with self.assertRaisesRegex(ReservationError, 'resize_requires_idle'):
            volume.resize_idle_capacity(old, new, reason='expired leases still retain ownership')
        with self.assertRaisesRegex(ReservationError, 'invalid_reservation_capacity'):
            volume.resize_idle_capacity(old, NEW, reason='cannot turn volume into host registry')
        self.assertEqual(Reservations.open_existing(database).capacity, old)


if __name__ == '__main__':
    unittest.main()
