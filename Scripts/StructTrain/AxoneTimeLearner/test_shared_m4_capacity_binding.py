"""Real DiskCapacity/SQLite fixtures in a bounded worker, never model claims."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
import uuid
import shared_m4_runtime_contract as h
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity

GIB = 1024**3
ARCHIVE = '7d37d9df-beda-4bdd-9cc2-7068e364f154'


class SharedM4Capacity(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.recipe = h.read(os.environ['AXONE_SHARED_M4_RECIPE'])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.data = self.root / 'data'; self.data.mkdir()
        self.claims = self.root / 'claims'; self.claims.mkdir(); self.registry = self.root / 'capacity'
        self.pool = DiskCapacity.create(self.registry, self.data, ARCHIVE, 'CC129017', 640 * GIB)
        self.identity = h.ids()[0]; self.value = copy.deepcopy(self.recipe)
        self.claim = h.acquire_claim(self.value, self.identity, self.claims)
    def ticket(self, identity=None, *, amount=8*GIB, compiled=h.COMPILED_ROOT, purpose='native'):
        identity = identity or self.identity
        return self.pool.reserve(h.claim_value(self.value, identity)['attempt_id'], identity,
            compiled, amount, uuid.uuid4().hex, purpose=purpose)
    def bind(self, ticket, record=None):
        self.claim.with_name('capacity.json').write_text(json.dumps(dict(path=str(ticket), record=record or h.raw_record(ticket))))
    def admit(self):
        return h.capacity_claim(self.identity, claims_registry=self.claims,
            capacity_registry=self.registry, expected_data_root=self.data)
    def close(self, ticket):
        t = h.read(ticket)
        pointer = dict(kind='axone_server15_archive_pointer', archive_id=ARCHIVE, volume_serial='CC129017',
            attempt_relative='NativeChecks/' + t['attempt_id'], total_bytes=17,
            status=dict(role='native', process_closure='not_started'))
        return self.pool.commit_closed(t['token'], 17, pointer)
    def test_real_ticket_outside_registry_is_accepted(self):
        ticket = self.ticket(); self.bind(ticket)
        self.assertFalse(ticket.is_relative_to(self.registry)); self.assertEqual(self.admit()['ticket_record'], h.raw_record(ticket))
    def test_other_reservation_does_not_change_this_identity(self):
        ticket = self.ticket(); self.bind(ticket); before = self.admit()
        self.ticket(h.ids()[1]); self.assertEqual(self.admit(), before)
    def test_other_settlement_does_not_change_this_identity(self):
        ticket = self.ticket(); self.bind(ticket); other = self.ticket(h.ids()[1]); before = self.admit()
        self.close(other); self.assertEqual(self.admit(), before)
    def test_all_eighty_attempts_are_accepted_by_actual_allocator(self):
        requests = [dict(attempt_id=h.claim_value(self.value, i)['attempt_id'], case_id=i,
            root_commit=h.COMPILED_ROOT, amount=8*GIB, owner_nonce=uuid.uuid4().hex, purpose='native') for i in h.ids()]
        paths = {}
        for offset in range(0, 80, 32): paths.update(self.pool.reserve_many(requests[offset:offset+32]))
        self.assertEqual(len(paths), 80)
        with self.pool.transaction() as db: self.assertEqual(self.pool.quantities(db)['reserved_bytes'], 640*GIB)
    def test_another_case_ticket_is_rejected(self):
        self.bind(self.ticket(h.ids()[1]))
        with self.assertRaises(ValueError): self.admit()
    def test_another_compiled_root_is_rejected(self):
        self.bind(self.ticket(compiled='f'*40))
        with self.assertRaises(ValueError): self.admit()
    def test_analysis_ticket_cannot_fund_native(self):
        self.bind(self.ticket(purpose='analysis'))
        with self.assertRaises(ValueError): self.admit()
    def test_insufficient_reserved_bytes_are_rejected(self):
        self.bind(self.ticket(amount=GIB))
        with self.assertRaises(ValueError): self.admit()
    def test_committed_own_ticket_cannot_authorize_native(self):
        ticket = self.ticket(); self.bind(ticket); self.close(ticket)
        with self.assertRaises(ValueError): self.admit()
    def test_modified_ticket_fails_even_with_new_file_digest(self):
        ticket = self.ticket(); value = h.read(ticket); value['owner_nonce'] = 'another_nonce_123456'
        ticket.write_text(json.dumps(value)); self.bind(ticket)
        with self.assertRaises(ValueError): self.admit()
    def test_copied_ticket_outside_authoritative_ticket_root_is_rejected(self):
        ticket = self.ticket(); copied = self.root / 'copied-ticket.json'; copied.write_bytes(ticket.read_bytes()); self.bind(copied)
        with self.assertRaises(ValueError): self.admit()
    def test_changed_declared_ticket_record_is_rejected(self):
        ticket = self.ticket(); record = h.raw_record(ticket); record['sha256'] = '0'*64; self.bind(ticket, record)
        with self.assertRaises(ValueError): self.admit()


if __name__ == '__main__': unittest.main()
