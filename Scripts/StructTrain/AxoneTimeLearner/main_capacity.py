"""Disk-only quantity reservations for new main-study outputs on server .15.

The database stays on the worker's C: drive. Immutable admission tickets live
on the declared data volume. Reservations never expire or release on PID age.
This does not replace the existing exclusive native-worker lock.
"""
from __future__ import annotations
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import time
import uuid


def need(value, reason):
    if not value:
        raise ValueError(reason)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def record(path):
    raw = Path(path).read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def _persist_ticket(path, ticket):
    with path.open('xb') as stream:
        stream.write(encoded(ticket)); stream.flush(); os.fsync(stream.fileno())


class DiskCapacity:
    @classmethod
    def create(cls, directory, disk_root, storage_id, volume_serial, capacity_bytes):
        directory, disk_root = Path(directory).resolve(), Path(disk_root).resolve(strict=True)
        need(not directory.exists() and type(capacity_bytes) is int and capacity_bytes > 0, 'main_capacity_new_registry_required')
        directory.mkdir(parents=True)
        capability = {'kind': 'axone_main_disk_capability', 'schema_version': 1,
            'pool_id': str(uuid.uuid4()), 'storage_id': storage_id, 'volume_serial': volume_serial,
            'disk_root': str(disk_root), 'capacity_bytes': capacity_bytes,
            'scope': 'unique_new_outputs_committed_or_reserved_through_this_registry',
            'expiry_releases_resources': False, 'os_disk_space_is_reserved': False}
        (directory/'capability.json').write_bytes(encoded(capability))
        with closing(sqlite3.connect(directory/'capacity.sqlite3')) as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
            db.execute('INSERT INTO metadata VALUES (?,?)', ('capability', json.dumps(capability, sort_keys=True)))
            db.execute('''CREATE TABLE allocations (token TEXT PRIMARY KEY, attempt_id TEXT UNIQUE NOT NULL,
                case_id TEXT NOT NULL, root_commit TEXT NOT NULL, requested INTEGER NOT NULL,
                actual INTEGER, state TEXT NOT NULL, owner_nonce TEXT NOT NULL, ticket_path TEXT NOT NULL,
                ticket_record TEXT NOT NULL, closure_record TEXT, created_utc REAL NOT NULL)''')
            db.commit()
        return cls(directory)

    def __init__(self, directory):
        self.directory = Path(directory).resolve(strict=True)
        need(not self.directory.is_symlink() and not self.directory.is_junction(), 'main_capacity_registry_reparse')
        self.capability = json.loads((self.directory/'capability.json').read_bytes())
        need(self.capability['kind'] == 'axone_main_disk_capability' and self.capability['schema_version'] == 1,
             'main_capacity_capability_kind')
        with closing(sqlite3.connect(self.directory/'capacity.sqlite3')) as db:
            persisted = json.loads(db.execute('SELECT value FROM metadata WHERE key=?', ('capability',)).fetchone()[0])
        need(persisted == self.capability, 'main_capacity_capability_changed')

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.directory/'capacity.sqlite3', timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                db.execute('ROLLBACK')
            raise
        finally:
            db.close()

    def quantities(self, db):
        reserved = db.execute("SELECT COALESCE(SUM(requested),0) FROM allocations WHERE state='reserved'").fetchone()[0]
        committed = db.execute("SELECT COALESCE(SUM(actual),0) FROM allocations WHERE state='committed'").fetchone()[0]
        return {'reserved_bytes': reserved, 'committed_bytes': committed,
                'capacity_bytes': self.capability['capacity_bytes']}

    def reserve(self, attempt_id, case_id, root_commit, amount, owner_nonce, purpose='native'):
        requests=[dict(attempt_id=attempt_id,case_id=case_id,root_commit=root_commit,amount=amount,
                       owner_nonce=owner_nonce,purpose=purpose)]
        return self.reserve_many(requests)[attempt_id]

    def reserve_many(self, requests):
        """Publish the complete allocation set in one SQLite transaction.

        No member is admissible until every ticket and database row is written.
        A filesystem failure rolls back all rows; orphan ticket files are kept
        as negative evidence and cannot be admitted or silently overwritten.
        """
        need(type(requests) is list and 1<=len(requests)<=32,'main_capacity_batch_inventory')
        for r in requests:
            need(type(r) is dict and set(r)=={'attempt_id','case_id','root_commit','amount','owner_nonce','purpose'},
                 'main_capacity_batch_request')
            need(type(r['attempt_id']) is str and re.fullmatch('[a-z][a-z0-9-]{1,95}',r['attempt_id']) and
                 type(r['case_id']) is str and re.fullmatch('[a-z0-9_]+',r['case_id']),'main_capacity_attempt_identity')
            need(type(r['root_commit']) is str and re.fullmatch('[0-9a-f]{40}',r['root_commit']) and
                 type(r['amount']) is int and 0<r['amount']<=2**63-1 and
                 type(r['owner_nonce']) is str and len(r['owner_nonce'])>=16,'main_capacity_reservation_arguments')
            need(r['purpose'] in ('native','analysis'),'main_capacity_reservation_purpose')
        need(len({r['attempt_id'] for r in requests})==len(requests),'main_capacity_batch_duplicate_attempt')
        need(len({r['root_commit'] for r in requests})==1,'main_capacity_batch_mixed_source')
        ticket_root = Path(self.capability['disk_root'])/'Reservations'/'MainDisk'
        ticket_root.mkdir(parents=True, exist_ok=True)
        need(not ticket_root.is_symlink() and not ticket_root.is_junction(), 'main_capacity_ticket_reparse')
        paths={r['attempt_id']:ticket_root/(r['attempt_id']+'.json') for r in requests}
        with self.transaction() as db:
            for r in requests:
                need(db.execute('SELECT 1 FROM allocations WHERE attempt_id=?',(r['attempt_id'],)).fetchone() is None,
                     'main_capacity_attempt_already_registered')
                need(not paths[r['attempt_id']].exists(),'main_capacity_ticket_path_already_exists')
            q = self.quantities(db)
            need(q['reserved_bytes']+q['committed_bytes']+sum(r['amount'] for r in requests)<=q['capacity_bytes'],
                 'main_capacity_quantity_exhausted')
            for r in requests:
                path=paths[r['attempt_id']]
                ticket={'kind':'axone_main_disk_reservation','schema_version':1,'token':str(uuid.uuid4()),
                    'pool_id':self.capability['pool_id'],'storage_id':self.capability['storage_id'],
                    'volume_serial':self.capability['volume_serial'],'disk_root':self.capability['disk_root'],
                    'registry_directory':str(self.directory),'attempt_id':r['attempt_id'],'case_id':r['case_id'],
                    'root_commit':r['root_commit'],'reserved_bytes':r['amount'],'owner_nonce':r['owner_nonce'],
                    'purpose':r['purpose'],'owner_pid_at_reservation':os.getpid(),'created_utc_unix':time.time()}
                _persist_ticket(path,ticket)
                db.execute('INSERT INTO allocations VALUES (?,?,?,?,?,NULL,?,?,?,?,NULL,?)',
                    (ticket['token'],r['attempt_id'],r['case_id'],r['root_commit'],r['amount'],'reserved',
                     r['owner_nonce'],str(path),json.dumps(record(path),sort_keys=True),ticket['created_utc_unix']))
        return paths

    def admit(self, ticket_path, *, case_id, root_commit, storage_id, minimum_bytes, purpose='native'):
        need(purpose in ('native','analysis'),'main_capacity_admission_purpose')
        path = Path(ticket_path).resolve(strict=True); ticket = json.loads(path.read_bytes())
        need(ticket['kind'] == 'axone_main_disk_reservation' and ticket['schema_version'] == 1 and ticket.get('purpose','native')==purpose and
             ticket['case_id'] == case_id and ticket['root_commit'] == root_commit and
             ticket['pool_id'] == self.capability['pool_id'] and ticket['storage_id'] == storage_id and
             ticket['storage_id'] == self.capability['storage_id'] and ticket['volume_serial'] == self.capability['volume_serial'] and
             ticket['reserved_bytes'] >= minimum_bytes, 'main_capacity_ticket_mismatch')
        with self.transaction() as db:
            row = db.execute('SELECT * FROM allocations WHERE token=?', (ticket['token'],)).fetchone()
            need(row is not None and row['state'] == 'reserved' and Path(row['ticket_path']).resolve(strict=True) == path and
                 json.loads(row['ticket_record']) == record(path), 'main_capacity_ticket_not_active')
            q = self.quantities(db)
            need(q['reserved_bytes']+q['committed_bytes'] <= q['capacity_bytes'], 'main_capacity_registry_overcommitted')
        return {'kind': 'axone_main_disk_admission', 'schema_version': 1, 'ticket': ticket,
                'ticket_record': record(path), 'quantities': q, 'native_worker_lock_still_required': True}

    def commit_closed(self, token, actual_bytes, verified_closure):
        need(type(actual_bytes) is int and actual_bytes >= 0, 'main_capacity_actual_bytes')
        # The dispatcher passes this only after standard archive verification.
        # The full pointer is retained; age or controller liveness cannot close a reservation.
        status = verified_closure['status']
        need(verified_closure['kind'] == 'axone_server15_archive_pointer' and
             status['role'] == 'native' and status['process_closure'] in ('bound_windows_job_closed', 'not_started'),
             'main_capacity_verified_closure_required')
        with self.transaction() as db:
            row = db.execute('SELECT * FROM allocations WHERE token=?', (token,)).fetchone()
            need(row is not None and row['state'] == 'reserved' and json.loads(row['ticket_record'])==record(row['ticket_path']) and
                 json.loads(Path(row['ticket_path']).read_bytes()).get('purpose','native')=='native' and
                 verified_closure['archive_id'] == self.capability['storage_id'] and
                 verified_closure['volume_serial'] == self.capability['volume_serial'] and
                 verified_closure['attempt_relative'] == 'NativeChecks/'+row['attempt_id'] and
                 verified_closure['total_bytes'] == actual_bytes, 'main_capacity_closure_identity')
            db.execute("UPDATE allocations SET state='committed',actual=?,closure_record=? WHERE token=?",
                       (actual_bytes, json.dumps(verified_closure, sort_keys=True), token))
            q = self.quantities(db)
        return {**q, 'exceeded_reservation': actual_bytes > row['requested'],
                'over_capacity': q['reserved_bytes']+q['committed_bytes'] > q['capacity_bytes']}

    def commit_analysis_closed(self,token,verified_pointer,closed_worker):
        """Account retained analysis bytes, without creating native evidence.

        Caller verifies the real archive pointer and the actual OwnedWorker
        result first. A failed but closed analysis still consumes real bytes.
        No PID/age release, native admission or training claim is performed.
        """
        status=verified_pointer['status'];job=closed_worker
        need(verified_pointer['kind']=='axone_server15_archive_pointer' and status['role']=='analysis' and
             type(status['analysis_complete']) is bool and type(verified_pointer['total_bytes']) is int and
             verified_pointer['total_bytes']>=0,'main_capacity_analysis_pointer_required')
        need(job['kind']=='axone_windows_owned_worker_result' and job['schema_version']==1 and
             job['ownership_scope']=='bound_windows_worker_job' and job['all_processes_closed'] is True and
             job['loaded_native_files_captured_by_this_wrapper'] is False and type(job['job_name']) is str and job['job_name'] and
             type(job['child_resumed']) is bool and type(job['returncode']) in (int,type(None)),
             'main_capacity_closed_analysis_worker_required')
        with self.transaction() as db:
            row=db.execute('SELECT * FROM allocations WHERE token=?',(token,)).fetchone()
            need(row is not None and row['state']=='reserved' and json.loads(row['ticket_record'])==record(row['ticket_path']),
                 'main_capacity_analysis_ticket_not_active')
            ticket=json.loads(Path(row['ticket_path']).read_bytes())
            need(ticket.get('purpose')=='analysis' and verified_pointer['archive_id']==self.capability['storage_id'] and
                 verified_pointer['volume_serial']==self.capability['volume_serial'] and
                 verified_pointer['attempt_relative']=='Experiments/'+row['attempt_id'],'main_capacity_analysis_closure_identity')
            actual=verified_pointer['total_bytes'];proof={'scope':'closed_analysis_outputs_only',
                'analysis_pointer':verified_pointer,'owned_worker_result':closed_worker,'native_execution_attested':False}
            db.execute("UPDATE allocations SET state='committed',actual=?,closure_record=? WHERE token=?",
                (actual,json.dumps(proof,sort_keys=True),token));q=self.quantities(db)
        return {**q,'exceeded_reservation':actual>row['requested'],
            'over_capacity':q['reserved_bytes']+q['committed_bytes']>q['capacity_bytes'],'native_execution_attested':False}
