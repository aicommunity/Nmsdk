"""Durable worker-local source/runtime and resource reservations.

Schemas1/2 retain path and quantity contracts. Explicit schema3 additionally
registers managed-unit launch intents before submission and checks their graph
before release/recovery. Schema4 binds a disk-only budget to an explicit volume
while keeping its SQLite database on the worker's local filesystem. Expiry
never releases resources automatically. This
is resource ownership evidence, not training or scientific acceptance.
"""
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import socket
import sqlite3
import time
import uuid


class ReservationError(RuntimeError):
    pass


def _require(value, reason):
    if not value:
        raise ReservationError(reason)


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _ttl(value):
    _require(type(value) in (int, float) and math.isfinite(value) and value > 0, 'invalid_reservation_ttl')
    return value


def _quantities(value, *, capacity=False, managed_units=False, disk_only=False):
    fields = {'disk_bytes'} if disk_only else {'slots', 'memory_bytes', 'disk_bytes'} | ({'tasks'} if managed_units else set())
    _require(type(value) is dict and set(value) == fields and
             all(type(v) is int and 0 <= v <= 2**63-1 for v in value.values()) and
             (disk_only or value['slots'] > 0) and (not capacity or all(v > 0 for v in value.values())),
             'invalid_reservation_capacity' if capacity else 'invalid_reservation_demands')
    return dict(value)


def _identity():
    _require(os.name == 'posix' and Path('/proc/self/stat').exists(), 'linux_worker_required')
    pid = os.getpid()
    return {'pid': pid, 'start_ticks': Path(f'/proc/{pid}/stat').read_text().rsplit(') ', 1)[1].split()[19],
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'uid': os.getuid(),
            'executable': str(Path(f'/proc/{pid}/exe').resolve(strict=True))}


def _owner_status(owner):
    try:
        if owner['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
            return 'boot_changed'
        proc = Path('/proc', str(owner['pid']))
        fields = (proc/'stat').read_text().rsplit(') ', 1)[1].split()
        if fields[19] != owner['start_ticks']:
            return 'pid_reused'
        if fields[0] in ('Z', 'X'):
            return 'exited'
        if proc.stat().st_uid != owner['uid'] or str((proc/'exe').resolve(strict=True)) != owner['executable']:
            return 'identity_changed'
        return 'identity_live'
    except (FileNotFoundError, ProcessLookupError):
        return 'missing'
    except (PermissionError, OSError):
        return 'unknown'


def _resources(values):
    _require(type(values) is list and 1 <= len(values) <= 64, 'invalid_reservation_resources')
    result, seen = [], set()
    for value in values:
        _require(type(value) is dict and set(value) == {'path', 'access'} and value['access'] in ('read', 'write') and
                 type(value['path']) is str and value['path'] and '\0' not in value['path'], 'invalid_reservation_resource')
        requested = Path(value['path']).absolute()
        canonical = requested.resolve(strict=False)
        _require(not canonical.exists() or canonical.is_dir(), 'reservation_requires_directory_tree')
        _require(str(canonical) not in seen, 'duplicate_reservation_resource')
        seen.add(str(canonical))
        result.append({'requested_path': str(requested), 'canonical_path': str(canonical), 'access': value['access']})
    return sorted(result, key=lambda row: row['canonical_path'])


def _overlap(left, right):
    a, b = Path(left), Path(right)
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def coalesce_resource_requests(values):
    """Merge identical producer requests; retain the registry's strict guard.

    A shared tool/SDK tree legitimately has two readers in the producer's
    description. A source/output collision must never become a write lease.
    Keep the first requested spelling so the normal alias guard remains active.
    """
    _require(type(values) is list and 1<=len(values)<=64, 'invalid_reservation_resources')
    result={}
    for value in values:
        parsed=_resources([value])[0];key=parsed['canonical_path']
        if key in result:
            _require(result[key]['access']==value['access'], 'reservation_resource_access_collision')
        else:
            result[key]=dict(value)
    return list(result.values())


def _disk_device(path):
    path = Path(path)
    while not path.exists():
        path = path.parent
    return path.stat().st_dev


def _ledger_tables(*, quantities, managed_units):
    return {
        'metadata': 'CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)',
        'leases': ('CREATE TABLE IF NOT EXISTS leases ('
                   'token TEXT PRIMARY KEY, job_id TEXT UNIQUE NOT NULL, owner TEXT NOT NULL, '
                   'resources TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN (\'held\',\'released\')), '
                   'created REAL NOT NULL, deadline REAL NOT NULL, updated REAL NOT NULL, release_note TEXT' +
                   (', demands TEXT NOT NULL' if quantities else '') +
                   (', controller TEXT NOT NULL' if managed_units else '') + ')'),
        **({'managed_unit_intents': ('CREATE TABLE IF NOT EXISTS managed_unit_intents ('
                                    'attempt_id TEXT PRIMARY KEY, token TEXT NOT NULL, '
                                    'directory TEXT UNIQUE NOT NULL, state TEXT NOT NULL, intent TEXT NOT NULL)')}
           if managed_units else {})}


def _normalized_sql(value):
    return ''.join(value.lower().replace('IF NOT EXISTS'.lower(), '').split())


class Reservations:
    """One SQLite WAL ledger on a local filesystem per worker; never on NFS."""
    @classmethod
    @contextmanager
    def _existing_reader(cls, database, *, managed_units=False):
        """Read persisted policy and records in one SQL read transaction."""
        _identity()
        _require(type(managed_units) is bool, 'invalid_managed_unit_policy')
        requested = Path(database).absolute()
        _require(not requested.is_symlink(), 'reservation_database_symlink')
        _require(requested.is_file(), 'reservation_existing_database_required')
        path = requested.resolve(strict=True)
        connection = None
        try:
            connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=10, isolation_level=None)
            connection.row_factory = sqlite3.Row
            connection.execute('BEGIN')  # deferred SELECT snapshot; no PRAGMA or writer reservation
            metadata = dict(connection.execute('SELECT key,value FROM metadata'))
            tables = dict(connection.execute("SELECT name,sql FROM sqlite_master WHERE type='table'"))
            schema = metadata.get('schema_version')
            _require(schema in ('1', '2', '3', '4') and metadata.get('worker_host') == socket.gethostname(),
                     'reservation_ledger_schema_or_worker_changed')
            _require(managed_units == (schema == '3'), 'reservation_existing_managed_policy_mismatch')
            capacity = None
            disk_root = None
            expected = {'schema_version', 'worker_host'}
            if schema != '1':
                expected |= {'capacity', 'disk_device'}
                try:
                    capacity = _quantities(json.loads(metadata.get('capacity', 'null')), capacity=True,
                                           managed_units=managed_units, disk_only=schema == '4')
                except (ValueError, TypeError) as error:
                    raise ReservationError('reservation_invalid_persisted_capacity') from error
                if schema == '4':
                    expected |= {'disk_root', 'database_device'}
                    _require(metadata.get('database_device') == str(path.parent.stat().st_dev),
                             'reservation_database_filesystem_changed')
                    disk_root = metadata.get('disk_root')
                    _require(type(disk_root) is str and Path(disk_root).is_absolute(),
                             'reservation_external_disk_root_required')
                    volume = Path(disk_root)
                    _require(volume.is_dir() and volume.resolve(strict=True) == volume and
                             not any(p.is_symlink() for p in (volume,*volume.parents)),
                             'reservation_external_disk_root_alias')
                    _require(metadata.get('disk_device') == str(volume.stat().st_dev),
                             'reservation_budget_filesystem_changed')
                else:
                    _require(metadata.get('disk_device') == str(path.parent.stat().st_dev), 'reservation_database_filesystem_changed')
            _require(set(metadata) == expected, 'reservation_existing_metadata_keys_changed')
            for name, sql in _ledger_tables(quantities=capacity is not None, managed_units=managed_units).items():
                _require(name in tables and _normalized_sql(tables[name]) == _normalized_sql(sql), 'reservation_existing_table_schema_changed')
            registry = cls.__new__(cls)
            registry._set_policy(requested, capacity=capacity, managed_units=managed_units, disk_root=disk_root)
            registry._existing_only = True;registry._initialized = True
            yield registry, connection
        except sqlite3.Error as error:
            raise ReservationError('reservation_existing_metadata_unreadable') from error
        finally:
            if connection is not None:connection.close()

    @classmethod
    def open_existing(cls, database, *, managed_units=False):
        """Reopen the existing writer API; never creates/migrates a ledger."""
        with cls._existing_reader(database, managed_units=managed_units) as (registry, _):
            pass
        with registry._transaction():
            pass
        return registry

    @classmethod
    def read_snapshot(cls, database, *, managed_units=False):
        """Consistent SQL-readonly observation, without constructor/writer APIs.

        SQLite may acquire reader locks/use existing WAL sidecars. This is no
        promise of filesystem byte immutability during concurrent writers.
        """
        requested = Path(database).absolute()
        _require(not any(p.is_symlink() for p in (requested, *requested.parents)), 'reservation_readonly_path_alias')
        _require(requested.is_file() and requested.resolve(strict=True) == requested, 'reservation_existing_database_required')
        before = requested.stat()
        with cls._existing_reader(requested, managed_units=managed_units) as (registry, connection):
            values, graphs = registry._inspection_rows(connection)
            result = registry._inspection_view(values, graphs)
            after = requested.stat()
            _require((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino) and registry.path == requested,
                     'reservation_readonly_database_identity_changed')
            result['SQL_access'] = 'mode=ro; BEGIN deferred; SELECT only'
            result['database_identity'] = {'path':str(requested), 'device':after.st_dev, 'inode':after.st_ino}
            return result

    @property
    def capacity(self):
        return dict(self._capacity) if self._capacity is not None else None

    def resize_idle_capacity(self, expected_capacity, capacity, *, reason):
        """Change an idle schema2 ledger atomically, retaining its identity.

        Every held lease blocks the change, including expired/dead owners.
        Callers must also verify closure of their recorded process groups.
        Existing clients with the former policy fail closed on their next
        transaction; open_existing clients read the new policy unchanged.
        No lease, deadline, resource path or recovery rule is modified.
        """
        _require(self.schema == '2', 'reservation_capacity_resize_requires_schema2')
        expected = _quantities(expected_capacity, capacity=True)
        updated = _quantities(capacity, capacity=True)
        _require(expected == self.capacity, 'reservation_capacity_resize_expected_mismatch')
        _require(updated != expected, 'reservation_capacity_resize_no_change')
        _require(type(reason) is str and 1 <= len(reason) <= 4096 and
                 not any(ord(c) < 32 for c in reason), 'reservation_capacity_resize_reason')
        record = dict(kind='timelearner_idle_capacity_change', schema_version=1,
                      before=expected, after=updated, reason=reason,
                      owner=_identity(), recorded=time.time(),
                      held_leases=0, scientific_verdict=None)
        encoded = _json(updated)
        with self._transaction() as connection:
            _require(connection.execute("SELECT 1 FROM leases WHERE state='held' LIMIT 1").fetchone() is None,
                     'reservation_capacity_resize_requires_idle')
            connection.execute('CREATE TABLE IF NOT EXISTS capacity_changes ('
                               'sequence INTEGER PRIMARY KEY, record TEXT NOT NULL)')
            connection.execute('INSERT INTO capacity_changes(record) VALUES (?)', (_json(record),))
            cursor = connection.execute('UPDATE metadata SET value=? WHERE key=? AND value=?',
                                        (encoded, 'capacity', _json(expected)))
            _require(cursor.rowcount == 1, 'reservation_capacity_resize_expected_mismatch')
        self._capacity = updated
        self.metadata['capacity'] = encoded
        return record

    def __init__(self, database, *, capacity=None, managed_units=False, disk_root=None):
        _identity()  # Reject unsupported workers before creating any ledger files.
        self._set_policy(database, capacity=capacity, managed_units=managed_units, disk_root=disk_root)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._existing_only = False
        self._initialized = False
        with self._transaction() as connection:
            tables = _ledger_tables(quantities=self.capacity is not None, managed_units=managed_units)
            for name in ('metadata', 'leases'):
                connection.execute(tables[name])
            for key, value in self.metadata.items():
                connection.execute('INSERT OR IGNORE INTO metadata VALUES (?,?)', (key, value))
                _require(connection.execute('SELECT value FROM metadata WHERE key=?', (key,)).fetchone()[0] == value,
                         'reservation_ledger_schema_or_worker_changed')
            if managed_units:
                connection.execute(tables['managed_unit_intents'])
        self._initialized = True

    def _set_policy(self, database, *, capacity, managed_units, disk_root=None):
        _require(type(managed_units) is bool and (not managed_units or capacity is not None),
                 'managed_unit_budget_policy_required')
        self.managed_units = managed_units
        self.requested_path = Path(database).absolute()
        _require(not self.requested_path.is_symlink(), 'reservation_database_symlink')
        self.path = self.requested_path.resolve(strict=False)
        self.host = socket.gethostname()
        self.disk_root = None
        self.disk_only = disk_root is not None
        _require(not self.disk_only or capacity is not None and not managed_units,
                 'reservation_external_disk_policy_required')
        if self.disk_only:
            volume = Path(disk_root)
            _require(volume.is_absolute() and volume.is_dir() and volume.resolve(strict=True) == volume and
                     not any(p.is_symlink() for p in (volume,*volume.parents)),
                     'reservation_external_disk_root_alias')
            self.disk_root = volume
        self._capacity = _quantities(capacity, capacity=True, managed_units=managed_units,
                                     disk_only=self.disk_only) if capacity is not None else None
        self.database_device = _disk_device(self.path.parent)
        self.disk_device = _disk_device(self.disk_root or self.path.parent) if capacity is not None else None
        self.schema = '4' if self.disk_only else '3' if managed_units else '2' if self.capacity is not None else '1'
        self.metadata = {'schema_version': self.schema, 'worker_host': self.host}
        if self.capacity is not None:
            self.metadata['capacity'] = _json(self.capacity)
            self.metadata['disk_device'] = str(self.disk_device)
        if self.disk_only:
            self.metadata['disk_root'] = str(self.disk_root)
            self.metadata['database_device'] = str(self.database_device)

    @contextmanager
    def _transaction(self):
        _require(not self.requested_path.is_symlink(), 'reservation_database_symlink')
        _require(self.requested_path.resolve(strict=False) == self.path, 'reservation_database_alias_changed')
        if self.capacity is not None:
            _require(self.path.parent.stat().st_dev == self.database_device, 'reservation_database_filesystem_changed')
            if self.disk_only:
                _require(self.disk_root.is_dir() and self.disk_root.resolve(strict=True) == self.disk_root and
                         not any(p.is_symlink() for p in (self.disk_root,*self.disk_root.parents)) and
                         self.disk_root.stat().st_dev == self.disk_device, 'reservation_budget_filesystem_changed')
        connection = (sqlite3.connect(self.path.as_uri() + '?mode=rw', uri=True, timeout=10, isolation_level=None)
                      if self._existing_only else sqlite3.connect(self.path, timeout=10, isolation_level=None))
        connection.row_factory = sqlite3.Row
        try:
            _require(connection.execute('PRAGMA journal_mode=WAL').fetchone()[0] == 'wal', 'reservation_wal_unavailable')
            connection.execute('PRAGMA synchronous=FULL')
            connection.execute('BEGIN IMMEDIATE')
            if self._initialized:
                for key, expected in self.metadata.items():
                    row = connection.execute('SELECT value FROM metadata WHERE key=?', (key,)).fetchone()
                    _require(row is not None and row[0] == expected, 'reservation_ledger_schema_or_worker_changed')
            yield connection
            connection.execute('COMMIT')
        except BaseException:
            if connection.in_transaction:
                connection.execute('ROLLBACK')
            raise
        finally:
            connection.close()

    def _decode(self, row):
        value = dict(row)
        try:
            value['owner'], value['resources'] = json.loads(value['owner']), json.loads(value['resources'])
            owner = value['owner']
            _require(set(owner) == {'pid', 'start_ticks', 'boot_id', 'uid', 'executable'} and
                     type(owner['pid']) is int and owner['pid'] > 0 and type(owner['uid']) is int and owner['uid'] >= 0 and
                     type(owner['start_ticks']) is str and owner['start_ticks'].isdigit() and
                     str(uuid.UUID(owner['boot_id'])) == owner['boot_id'] and
                     type(owner['executable']) is str and Path(owner['executable']).is_absolute(), 'corrupt_reservation_owner')
            _require(value['state'] in ('held', 'released') and type(value['resources']) is list and value['resources'] and
                     all(type(r) is dict and set(r) == {'requested_path', 'canonical_path', 'access'} and
                         all(type(r[k]) is str and Path(r[k]).is_absolute() for k in ('requested_path', 'canonical_path')) and
                         '..' not in Path(r['canonical_path']).parts and r['access'] in ('read', 'write') for r in value['resources']),
                     'corrupt_reservation_resources')
            if 'demands' in value:
                value['demands'] = _quantities(json.loads(value['demands']), managed_units=self.managed_units,
                                              disk_only=self.disk_only)
            if self.managed_units:
                value['controller'] = json.loads(value['controller'])
                from .managed_reservation_graph import validate_controller
                validate_controller(value['controller'], value['owner'], value['demands'])
        except (ValueError, TypeError, KeyError) as error:
            raise ReservationError('corrupt_reservation_record') from error
        return value

    def reserve(self, job_id, resources, *, ttl_seconds=30, demands=None, controller_directory=None):
        _require(type(job_id) is str and 1 <= len(job_id) <= 128 and
                 not any(ord(c) < 32 for c in job_id), 'invalid_reservation_job_id')
        resources = _resources(resources);ttl_seconds = _ttl(ttl_seconds)
        if self.capacity is None:
            _require(demands is None, 'reservation_budget_policy_required')
        else:
            demands = _quantities(demands, managed_units=self.managed_units, disk_only=self.disk_only)
            self._validate_disk_resources(resources)
        owner, now, token = _identity(), time.time(), str(uuid.uuid4())
        controller = None
        if self.managed_units:
            from .managed_reservation_graph import capture_controller
            controller = capture_controller(controller_directory, owner, demands)
        else:
            _require(controller_directory is None, 'managed_unit_budget_policy_required')
        with self._transaction() as connection:
            _require(connection.execute('SELECT 1 FROM leases WHERE job_id=?', (job_id,)).fetchone() is None,
                     'reservation_job_already_recorded')
            used = {key: 0 for key in self.capacity or {}}
            for row in connection.execute('SELECT * FROM leases WHERE state=\'held\''):
                held = self._decode(row)
                _require(not any(_overlap(a['canonical_path'], b['canonical_path']) and
                                 'write' in (a['access'], b['access']) for a in resources for b in held['resources']),
                         'reservation_resource_conflict')
                for key in used:
                    used[key] += held['demands'][key]
            if self.capacity is not None:
                _require(all(used[key]+demands[key] <= self.capacity[key] for key in used),
                         'reservation_capacity_exhausted')
            values = (token, job_id, _json(owner), _json(resources), 'held', now, now+ttl_seconds, now)
            connection.execute('INSERT INTO leases VALUES (?,?,?,?,?,?,?,?,NULL'+
                               (',?' if self.capacity is not None else '')+(',?' if self.managed_units else '')+')',
                               values+((_json(demands),) if self.capacity is not None else ())+
                               ((_json(controller),) if self.managed_units else ()))
        return {'token': token, 'job_id': job_id, 'owner': owner, 'resources': resources, 'state': 'held',
                **({'demands': demands} if self.capacity is not None else {}),
                **({'controller': controller} if self.managed_units else {}), 'scientific_verdict': None}

    def _owned(self, connection, token):
        _require(type(token) is str, 'invalid_reservation_token')
        row = connection.execute('SELECT * FROM leases WHERE token=?', (token,)).fetchone()
        _require(row is not None, 'reservation_token_unknown')
        value = self._decode(row)
        _require(value['state'] == 'held', 'reservation_not_held')
        _require(value['owner'] == _identity(), 'reservation_not_owned_by_caller')
        return value

    def heartbeat(self, token, *, ttl_seconds=30):
        ttl_seconds = _ttl(ttl_seconds)
        with self._transaction() as connection:
            self._owned(connection, token)
            now = time.time()
            connection.execute('UPDATE leases SET updated=?,deadline=? WHERE token=?', (now, now+ttl_seconds, token))

    def validate_paths(self, token):
        with self._transaction() as connection:
            value = self._owned(connection, token)
            self._validate_lease_paths(value)
        return True

    def _validate_lease_paths(self, lease):
        _require(all(str(Path(r['requested_path']).resolve(strict=False)) == r['canonical_path']
                     for r in lease['resources']), 'reservation_path_alias_changed')
        if self.capacity is not None:
            self._validate_disk_resources(lease['resources'])

    def _validate_disk_resources(self, resources):
        # Each budget covers one actual filesystem. A multi-volume producer
        # holds its worker/local lease plus explicit schema4 volume leases;
        # it must not silently charge an SMB write to the local disk budget.
        _require(all(r['access'] == 'read' or _disk_device(r['canonical_path']) == self.disk_device
                     for r in resources), 'reservation_disk_filesystem_mismatch')

    def release(self, token, *, note):
        _require(type(note) is str and bool(note.strip()) and len(note) <= 1024, 'reservation_release_reason_required')
        with self._transaction() as connection:
            value = self._owned(connection, token)
            if self.managed_units:
                from .managed_reservation_graph import require_closed_graph
                require_closed_graph(connection, value, owner_closed=False)
            connection.execute('UPDATE leases SET state=\'released\',updated=?,release_note=? WHERE token=?',
                               (time.time(), note, token))

    def recover_closed_worker(self, token, contained_directory, *, note):
        """Explicitly release a dead whole-worker owner after kernel closure.

        A closed child unit does not prove closure of an outside controller.
        Therefore only a lease whose original owner was this unit's bound main
        process is eligible. Legacy outside-controller leases stay held.
        This records resource recovery, never successful execution or science.
        """
        from .contained_process import inspect as inspect_contained
        _require(type(token) is str, 'invalid_reservation_token')
        _require(type(note) is str and bool(note.strip()) and len(note) <= 1024,
                 'reservation_release_reason_required')
        directory = Path(contained_directory).resolve(strict=True)
        with self._transaction() as connection:
            row = connection.execute('SELECT * FROM leases WHERE token=?', (token,)).fetchone()
            _require(row is not None, 'reservation_token_unknown')
            lease = self._decode(row)
            _require(lease['state'] == 'held', 'reservation_not_held')
            caller, owner = _identity(), lease['owner']
            _require(caller['uid'] == owner['uid'] and caller['boot_id'] == owner['boot_id'],
                     'reservation_recovery_worker_epoch_changed')
            owner_status = _owner_status(owner)
            _require(owner_status in ('missing', 'exited', 'pid_reused'), 'reservation_recovery_owner_not_closed')
            closure = inspect_contained(directory)  # Fresh manager AND kernel readback, not a cached receipt.
            request = json.loads((directory/'request.json').read_text(encoding='utf-8'))
            binding = closure['binding']
            _require(request['uid'] == owner['uid'] and request['boot_id'] == owner['boot_id'] and
                     binding['request_sha256'] == request['sha256'] and
                     binding['initial_main_pid'] == owner['pid'] and
                     binding['initial_start_ticks'] == owner['start_ticks'],
                     'reservation_recovery_unit_does_not_own_worker')
            _require(closure['all_processes_closed'] is True, 'reservation_recovery_descendants_not_closed')
            graph = None
            if self.managed_units:
                from .managed_reservation_graph import require_closed_graph
                _require(str(directory) == lease['controller']['directory'] and
                         binding == lease['controller']['binding'], 'managed_controller_binding_changed')
                graph = require_closed_graph(connection, lease, owner_closed=True)
            # Recheck after the external readback, retaining the SQLite write lock.
            _require(_owner_status(owner) in ('missing', 'exited', 'pid_reused'),
                     'reservation_recovery_owner_not_closed')
            now = time.time()
            event = {'kind': 'timelearner_closed_worker_recovery', 'schema_version': 1,
                     'token': token, 'job_id': lease['job_id'], 'recorded_unix': now,
                     'administrator': caller, 'owner': owner, 'owner_status': owner_status,
                     'contained_directory': str(directory), 'closure': closure, 'note': note,
                     'resources': lease['resources'], 'scientific_verdict': None,
                     'successful_execution_attested': False}
            if graph is not None:
                event['managed_unit_graph'] = graph
            connection.execute('CREATE TABLE IF NOT EXISTS closed_worker_recoveries ('
                               'token TEXT PRIMARY KEY, recorded REAL NOT NULL, event TEXT NOT NULL)')
            connection.execute('INSERT INTO closed_worker_recoveries VALUES (?,?,?)', (token, now, _json(event)))
            connection.execute('UPDATE leases SET state=\'released\',updated=?,release_note=? WHERE token=?',
                               (now, note, token))
        return event

    def recover_closed_external_controller(self, token, contained_directories, *, note):
        """Explicit recovery for a dead outside controller and its bound children.

        The first unit must name the lease owner as its original launcher.
        Further units must name that first unit's bound main as their launcher.
        All supplied units are freshly checked closed. This legacy quantity
        lease operation never infers execution success or scientific validity.
        """
        from .contained_process import inspect as inspect_contained
        _require(not self.managed_units, 'external_controller_recovery_requires_legacy_quantity_lease')
        _require(type(note) is str and bool(note.strip()) and len(note)<=1024,
                 'reservation_release_reason_required')
        _require(type(contained_directories) is list and bool(contained_directories),
                 'external_controller_recovery_directories_required')
        directories=[Path(p).resolve(strict=True) for p in contained_directories]
        _require(len(directories)==len(set(directories)), 'external_controller_recovery_duplicate_directory')
        with self._transaction() as connection:
            row=connection.execute('SELECT * FROM leases WHERE token=?',(token,)).fetchone()
            _require(row is not None,'reservation_token_unknown')
            lease=self._decode(row);owner=lease['owner'];caller=_identity()
            _require(lease['state']=='held','reservation_not_held')
            _require(caller['uid']==owner['uid'] and caller['boot_id']==owner['boot_id'],
                     'reservation_recovery_worker_epoch_changed')
            _require(_owner_status(owner) in ('missing','exited','pid_reused'),
                     'reservation_recovery_owner_not_closed')
            groups=[];expected=owner
            for index,directory in enumerate(directories):
                closure=inspect_contained(directory)
                request=json.loads((directory/'request.json').read_text(encoding='utf-8'))
                controller=request['controller'];binding=closure['binding']
                _require(all(controller.get(k)==expected[k] for k in ('pid','start_ticks')) and
                         request['uid']==owner['uid'] and request['boot_id']==owner['boot_id'] and
                         binding['request_sha256']==request['sha256'],
                         'external_controller_recovery_ancestry_changed')
                _require(closure['all_processes_closed'] is True,'reservation_recovery_descendants_not_closed')
                groups.append(dict(directory=str(directory),closure=closure))
                if index==0:
                    expected=dict(uid=owner['uid'],boot_id=owner['boot_id'],
                                  pid=binding['initial_main_pid'],start_ticks=binding['initial_start_ticks'])
            _require(_owner_status(owner) in ('missing','exited','pid_reused'),
                     'reservation_recovery_owner_not_closed')
            now=time.time()
            event=dict(kind='timelearner_closed_external_controller_recovery',schema_version=1,
                token=token,job_id=lease['job_id'],recorded_unix=now,administrator=caller,owner=owner,
                owner_status=_owner_status(owner),groups=groups,note=note,resources=lease['resources'],
                complete_child_inventory_is_callers_obligation=True,
                successful_execution_attested=False,scientific_verdict=None)
            connection.execute('CREATE TABLE IF NOT EXISTS closed_worker_recoveries ('
                               'token TEXT PRIMARY KEY, recorded REAL NOT NULL, event TEXT NOT NULL)')
            connection.execute('INSERT INTO closed_worker_recoveries VALUES (?,?,?)',(token,now,_json(event)))
            connection.execute('UPDATE leases SET state=\'released\',updated=?,release_note=? WHERE token=?',
                               (now,note,token))
        return event

    def register_managed_intent(self, token, directory, attempt_id, *, memory_bytes, tasks, maximum_wall_seconds):
        _require(self.managed_units, 'managed_unit_ledger_v3_required')
        from .managed_reservation_graph import register_intent
        with self._transaction() as connection:
            lease = self._owned(connection, token)
            self._validate_lease_paths(lease)
            return register_intent(connection, lease, directory, attempt_id,
                                   memory_bytes=memory_bytes, tasks=tasks, maximum_wall_seconds=maximum_wall_seconds)

    def mark_managed_submitted(self, token, attempt_id):
        return self._managed_transition(token, attempt_id, 'submitted')

    def mark_managed_bound(self, token, attempt_id):
        return self._managed_transition(token, attempt_id, 'bound')

    def abort_managed_unsubmitted(self, token, attempt_id):
        return self._managed_transition(token, attempt_id, 'aborted')

    def _managed_transition(self, token, attempt_id, state):
        _require(self.managed_units, 'managed_unit_ledger_v3_required')
        from .managed_reservation_graph import transition
        with self._transaction() as connection:
            lease = self._owned(connection, token)
            self._validate_lease_paths(lease)
            return transition(connection, lease, attempt_id, state)

    def recovery_history(self):
        """Read the immutable recovery events; old ledger schemas remain usable."""
        with self._transaction() as connection:
            present = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                                         ('closed_worker_recoveries',)).fetchone()
            return ([json.loads(row['event']) for row in connection.execute(
                'SELECT event FROM closed_worker_recoveries ORDER BY recorded,token')] if present else [])

    def inspect(self):
        with self._transaction() as connection:
            values, graphs = self._inspection_rows(connection)
        return self._inspection_view(values, graphs)

    def _inspection_rows(self, connection):
        values = [self._decode(row) for row in connection.execute('SELECT * FROM leases ORDER BY created,token')]
        graphs = ([{'token':row['token'], 'state':row['state'], 'intent':json.loads(row['intent'])}
            for row in connection.execute('SELECT * FROM managed_unit_intents ORDER BY attempt_id')] if self.managed_units else None)
        return values, graphs

    def _inspection_view(self, values, graphs):
        now = time.time()
        for value in values:
            value['heartbeat_expired'] = value['deadline'] < now
            value['owner_status'] = _owner_status(value['owner'])
            value['inspection_required'] = value['state'] == 'held' and (value['heartbeat_expired'] or value['owner_status'] != 'identity_live')
            value['scientific_verdict'] = None
        result = {'kind': 'timelearner_worker_resource_reservations', 'schema_version': int(self.schema), 'worker_host': self.host,
                'leases': values, 'automatic_release_on_expiry': False, 'execution_attested': False, 'scientific_verdict': None}
        if graphs is not None:
            result['managed_unit_intents'] = graphs
            result['managed_unit_states_are_declarations'] = True
        if self.capacity is not None:
            used = {key: sum(v['demands'][key] for v in values if v['state'] == 'held') for key in self.capacity}
            _require(all(used[key] <= self.capacity[key] for key in used), 'reservation_capacity_exhausted')
            result.update(capacity=dict(self.capacity), reserved=used,
                          available={key: self.capacity[key]-used[key] for key in used},
                          disk_device=self.disk_device,
                          os_resource_limits_enforced=False)
        return result
