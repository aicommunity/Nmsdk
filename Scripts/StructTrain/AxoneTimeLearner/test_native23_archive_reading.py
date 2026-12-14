"""Private file/SQLite fixtures; no global pool, model, Native or old suite."""
import copy
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from Scripts.StructTrain.AxoneTimeLearner import native23_archive_reading as a
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    return dict(path=str(path),**a.record(path))


def file(path,raw=b'fixture'):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    return dict(path=str(path),**a.record(path))


def job():
    return dict(execution='completed',validity='valid',returncode=0,
                all_processes_closed=True,descendants_terminated=False)


class Native23ArchiveReadingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base/'data';self.root.mkdir()
        self.policy = dict(attempt_id='native23-fixture',case_id='native23_fixture',archive_id='fixture-archive',
            volume_serial='FAKE0000',compiled_base_root='686dbaf1267f2844f9eab939038617f0e9f7ae5c',
            maximum_archive_files=64,maximum_archive_bytes=1024**2,reserved_bytes=65536,
            capacity_registry=str(self.base/'registry'))
        write(self.root/'archive.root.json',dict(kind='nmsdk_axone_timelearner_data_root',schema_version=1,
            archive_id=self.policy['archive_id'],volume_serial='FAKE0000',computer='AQUA3060',
            file_system='NTFS',authoritative_root=str(self.root)))
        self.attempt = self.root/'NativeChecks'/self.policy['attempt_id'];self.attempt.mkdir(parents=True)
        file(self.attempt/'raw/one.dat',b'one');file(self.attempt/'raw/two.dat',b'two')
        self.make_seal()
        self.pool = DiskCapacity.create(self.base/'registry',self.root,self.policy['archive_id'],'FAKE0000',1024**2)
        self.ticket = self.pool.reserve(self.policy['attempt_id'],self.policy['case_id'],self.policy['compiled_base_root'],
                                        65536,'fixture-owner-nonce')
        self.ticket_ref = dict(path=str(self.ticket),**a.record(self.ticket))
        self.ticket_value = a.read(self.ticket)
        self.pool.commit_closed(self.ticket_value['token'],self.pointer['total_bytes'],self.pointer)

    def make_seal(self):
        status = dict(role='native',process_closure='bound_windows_job_closed',scientific_verdict=None)
        files = {f.relative_to(self.attempt).as_posix():a.record(f) for f in self.attempt.rglob('*') if f.is_file()}
        manifest = dict(kind='axone_server15_attempt_manifest',schema_version=1,
            archive_id=self.policy['archive_id'],volume_serial='FAKE0000',marker=a.record(self.root/'archive.root.json'),
            attempt_relative='NativeChecks/'+self.policy['attempt_id'],status=status,files=files,
            file_count=len(files),total_bytes=sum(v['bytes'] for v in files.values()))
        relative = 'Seals/'+self.policy['attempt_id']+'/manifest.json'
        ref = write(self.root/relative,manifest)
        self.pointer = dict(kind='axone_server15_archive_pointer',schema_version=1,
            archive_id=self.policy['archive_id'],volume_serial='FAKE0000',computer='AQUA3060',
            authoritative_root=str(self.root),attempt_relative=manifest['attempt_relative'],
            manifest_relative=relative,manifest={k:ref[k] for k in ('bytes','sha256')},
            status=status,file_count=len(files),total_bytes=manifest['total_bytes'],
            integrity='two_equal_full_inventories',scientific_verdict=None)
        self.pointer_ref = write(self.root/'Seals'/self.policy['attempt_id']/'pointer.archive.json',self.pointer)

    def snap(self):
        return a.snapshot(self.root,self.policy,self.pointer_ref)

    def alloc(self):
        return a.allocation(self.root,self.policy,self.pointer,self.ticket_ref)

    def mutate_row(self,sql,arguments):
        with closing(sqlite3.connect(self.base/'registry/capacity.sqlite3')) as db:
            with db:db.execute(sql,arguments)

    def source_fixture(self):
        blobs = {};rows = []
        names = ('run-arbor-native396.py','launch-native396-preflight.py','native_test_extension.py',
                 'archive_sealer.py','Register-AxoneOwnedPipeline.ps1','runtime_backend_binding.py')
        for name in names:
            raw = ('fixture '+name).encode();path='fixture/'+name
            blobs[('',a.NATIVE_ROOT,path)] = raw
            row = dict(name=name,workspace_path=path,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());rows.append(row)
            if name not in ('launch-native396-preflight.py','Register-AxoneOwnedPipeline.ps1'):
                file(self.attempt/('execution-source-'+name),raw)
        raw = (json.dumps(self.policy,sort_keys=True)+'\n').encode()
        blobs[('Bin',a.NATIVE_BIN,'fixture/protocol.json')] = raw
        file(self.attempt/'execution-source-protocol.json',raw);write(self.attempt/'source-protocol.json',self.policy)
        own = dict(root_commit=a.NATIVE_ROOT,bin_commit=a.NATIVE_BIN,workspace_path=rows[0]['workspace_path'],
            entry_record={k:rows[0][k] for k in ('bytes','sha256')},files=rows,policy_workspace_path='fixture/protocol.json',
            policy_record=a.record(self.attempt/'execution-source-protocol.json'))
        write(self.attempt/'execution-source-source.json',own)
        return own,blobs

    def test_full_inventory_and_committed_allocation_are_read_without_db_writes(self):
        before = (self.base/'registry/capacity.sqlite3').read_bytes()
        first = self.snap();quantity = self.alloc();second = self.snap()
        self.assertEqual(first,second)
        self.assertEqual(before,(self.base/'registry/capacity.sqlite3').read_bytes())
        self.assertEqual(quantity['state'],'committed')
        self.assertTrue(quantity['registry_read_only'])
        self.assertFalse(first['actual_volume_checked_by_this_component'])

    def test_equal_length_changed_payload_cannot_pass_full_hashes(self):
        (self.attempt/'raw/one.dat').write_bytes(b'ONE')
        with self.assertRaisesRegex(ValueError,'full_inventory'):self.snap()

    def test_missing_and_extra_file_cannot_pass_inventory(self):
        file(self.attempt/'extra.dat')
        with self.assertRaises(ValueError):self.snap()
        (self.attempt/'extra.dat').unlink();(self.attempt/'raw/one.dat').unlink()
        with self.assertRaises(ValueError):self.snap()

    def test_pointer_location_and_member_escapes_are_rejected(self):
        fake = file(self.root/'another-pointer.json',Path(self.pointer_ref['path']).read_bytes())
        with self.assertRaises(ValueError):a.snapshot(self.root,self.policy,fake)
        for name in ('../registry','C:/data','raw//one.dat','raw\\one.dat','./raw/one.dat'):
            with self.subTest(name=name),self.assertRaises(ValueError):a.member(self.attempt,name)

    def test_marker_manifest_and_declared_budgets_are_bound(self):
        for key,value in (('archive_id','other'),('volume_serial','BAD'),('maximum_archive_files',1),('maximum_archive_bytes',1)):
            p={**self.policy,key:value}
            with self.subTest(key=key),self.assertRaises(ValueError):a.snapshot(self.root,p,self.pointer_ref)
        path=self.root/'Seals'/self.policy['attempt_id']/'manifest.json'
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(ValueError):self.snap()

    def test_reserved_or_wrong_actual_or_wrong_closure_is_not_settled(self):
        for field,value in (('state','reserved'),('actual',0),('closure_record','{}')):
            with self.subTest(field=field):
                self.mutate_row('UPDATE allocations SET '+field+'=?',(value,))
                with self.assertRaises(ValueError):self.alloc()
                self.mutate_row('UPDATE allocations SET state=?,actual=?,closure_record=?',
                    ('committed',self.pointer['total_bytes'],json.dumps(self.pointer,sort_keys=True)))

    def test_changed_ticket_or_capability_cannot_rebind_completed_row(self):
        original=self.ticket.read_bytes();self.ticket.write_bytes(original+b' ')
        with self.assertRaises(ValueError):self.alloc()
        self.ticket.write_bytes(original)
        cap_path=self.base/'registry/capability.json';cap=a.read(cap_path);cap['capacity_bytes']+=1;write(cap_path,cap)
        with self.assertRaises(ValueError):self.alloc()

    def test_other_pool_allocations_may_advance_without_changing_this_row(self):
        before=self.alloc()
        self.pool.reserve('another-fixture','another_case',self.policy['compiled_base_root'],4096,'another-owner-nonce')
        after=self.alloc()
        self.assertNotEqual(before['current_quantities'],after['current_quantities'])
        self.assertEqual({k:v for k,v in before.items() if k!='current_quantities'},
                         {k:v for k,v in after.items() if k!='current_quantities'})

    def test_missing_sqlite_database_is_not_implicitly_created(self):
        database=self.base/'registry/capacity.sqlite3';database.unlink()
        with self.assertRaises((ValueError,OSError)):self.alloc()
        self.assertFalse(database.exists())

    def test_duplicate_json_keys_and_nonfinite_constants_are_rejected(self):
        path=self.base/'invalid.json'
        for raw in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":Infinity}'):
            path.write_bytes(raw)
            with self.subTest(raw=raw),self.assertRaises(ValueError):a.read(path)

    def test_archived_and_git_metadata_only_source_scopes_are_distinct(self):
        _,blobs=self.source_fixture()
        result=a.execution_sources(self.attempt,self.policy,lambda *args:blobs[args],lambda *_:a.NATIVE_BIN)
        self.assertEqual(result['archived_source_files_checked'],4)
        self.assertEqual(len(result['git_metadata_only_source_files']),2)
        self.assertFalse(result['metadata_only_files_claimed_as_archived'])
        self.assertFalse((self.attempt/'execution-source-Register-AxoneOwnedPipeline.ps1').exists())

    def test_archived_helper_tamper_and_wrong_gitlink_rejected(self):
        _,blobs=self.source_fixture()
        with self.assertRaises(ValueError):
            a.execution_sources(self.attempt,self.policy,lambda *args:blobs[args],lambda *_:'a'*40)
        (self.attempt/'execution-source-native_test_extension.py').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            a.execution_sources(self.attempt,self.policy,lambda *args:blobs[args],lambda *_:a.NATIVE_BIN)

    def test_git_metadata_only_file_cannot_claim_unmatched_git_bytes(self):
        own,blobs=self.source_fixture();own['files'][1]['sha256']='0'*64
        write(self.attempt/'execution-source-source.json',own)
        with self.assertRaises(ValueError):
            a.execution_sources(self.attempt,self.policy,lambda *args:blobs[args],lambda *_:a.NATIVE_BIN)

    def test_csv_limit_complete_rows_and_finite_values(self):
        path=self.base/'trace.csv';valid='1,2,3\n'*601;path.write_text(valid,encoding='utf-8')
        self.assertEqual(len(a.csv_rows(path)),601)
        for raw in ('1,2,3\n'*600,valid+'1,2,3\n','NaN,2,3\n'*601,'1,2\n'*601):
            path.write_text(raw,encoding='utf-8')
            with self.subTest(),self.assertRaises(ValueError):a.csv_rows(path)

    def test_current_loaded_modules_are_rehashed_without_lifetime_claim(self):
        ref=file(self.base/'fixture.dll',b'fixture dll')
        row=dict(path=ref['path'],size=ref['bytes'],sha256=ref['sha256'])
        result=a.loaded_bytes(dict(boundary=[row],loaded=[copy.deepcopy(row)]))
        self.assertEqual(result['current_files_rehashed'],1)
        self.assertFalse(result['lifetime_loader_closure_attested'])
        file(self.base/'fixture.dll',b'changed dll')
        with self.assertRaises(ValueError):a.loaded_bytes(dict(boundary=[row],loaded=[row]))

    def test_duplicate_and_disagreeing_loaded_records_are_not_hidden(self):
        ref=file(self.base/'fixture.dll',b'fixture dll')
        row=dict(path=ref['path'],size=ref['bytes'],sha256=ref['sha256'])
        for rows in (dict(boundary=[row,row],loaded=[row]),
                     dict(boundary=[row],loaded=[{**row,'sha256':'0'*64}])):
            with self.subTest(),self.assertRaises(ValueError):a.loaded_bytes(rows)
