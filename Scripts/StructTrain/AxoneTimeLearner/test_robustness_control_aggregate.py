"""Archive components, real byte streams and SQLite; no synthetic Native admission."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_control_aggregate as p
import run_robustness_control_aggregate as runner
import test_framed_artifacts as framed
from main_capacity import DiskCapacity, record

ROOT = 'a'*40


def write(path, value):path.write_text(json.dumps(value), encoding='utf-8')


def capture(folder):
    retained = folder/'retained-group-registry';retained.mkdir()
    file = retained/'meta.json';file.write_bytes(b'{"unit_metadata_only":true}')
    original = Path(r'E:\Nmsdk-AxoneTimeLearner-Data\GroupWorkers\unit-metadata-not-native')
    value = {'directory': str(original), 'files': [{'source_path': str(original/'meta.json'),
        'retained_relative': 'retained-group-registry/meta.json', **record(file)}]}
    write(folder/'group-capture.json', value)
    return value, file


def owner_fixture(folder):
    entry = folder/'unit-entry.py';entry.write_bytes(b'# Metadata fixture only; not executed.\n')
    job = 'Local\\AxoneWorker-unit-metadata-only'
    result = {'kind':'axone_windows_owned_worker_result', 'schema_version':1,
        'ownership_scope':'bound_windows_worker_job', 'all_processes_closed':True, 'validity':'valid',
        'execution':'completed', 'returncode':0, 'child_resumed':True, 'descendants_terminated':False,
        'loaded_native_files_captured_by_this_wrapper':False, 'job_name':job,
        'process_times':{'creation_filetime':'10','exit_filetime':'20'}}
    owner = {'pid':123, 'executable':'unit-python', 'creation_filetime':'10', 'job_name':job}
    request = {'job_name':job, 'entry':{'path':str(entry),'size':entry.stat().st_size,'sha256':p.c.b.h.sha(entry.read_bytes())},
        'memory_bytes':100, 'maximum_processes':2, 'maximum_wall_seconds':3, 'working_directory':str(folder)}
    for name,value in [('result.json',result),('owned-process.json',owner),('request.json',request)]:write(folder/name,value)
    return entry, result, owner, request


def ledger(folder, commit=True):
    data = folder/'data';data.mkdir()
    pool = DiskCapacity.create(folder/'registry', data, p.c.b.h.ARCHIVE, 'UNIT_TEST_ONLY', 10000)
    path = pool.reserve('unit-analysis-01','unit_analysis',ROOT,1000,'unit-owner-nonce-0123456789',purpose='analysis')
    job = {'kind':'axone_windows_owned_worker_result','schema_version':1,'ownership_scope':'bound_windows_worker_job',
        'all_processes_closed':True,'loaded_native_files_captured_by_this_wrapper':False,'job_name':'unit-not-a-real-job',
        'child_resumed':False,'returncode':1}
    pointer = {'kind':'axone_server15_archive_pointer','archive_id':p.c.b.h.ARCHIVE,'volume_serial':'UNIT_TEST_ONLY',
        'attempt_relative':'Experiments/unit-analysis-01','total_bytes':123,
        'status':{'role':'analysis','analysis_complete':False}}
    ticket = p.c.b.h.read(path)
    if commit:pool.commit_analysis_closed(ticket['token'],pointer,job)
    return pool,path,pointer,job


class AggregateComponents(unittest.TestCase):
    def test_retained_registry_can_be_read_without_original_directory(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);value,file=capture(folder)
            _,_,mapping=p.retained_capture(folder)
            self.assertEqual(mapping[value['files'][0]['source_path']],file)

    def test_changed_retained_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);_,file=capture(folder);file.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'retained_registry_member'):p.retained_capture(folder)

    def test_unlisted_registry_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);_,file=capture(folder);(file.parent/'extra').write_bytes(b'extra')
            with self.assertRaisesRegex(ValueError,'registry_inventory'):p.retained_capture(folder)

    def test_original_registry_path_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);value,_=capture(folder);value['files'][0]['source_path']=r'E:\unrelated\meta.json';write(folder/'group-capture.json',value)
            with self.assertRaisesRegex(ValueError,'registry_member'):p.retained_capture(folder)

    def test_duplicate_registry_member_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);value,_=capture(folder);value['files']*=2;write(folder/'group-capture.json',value)
            with self.assertRaisesRegex(ValueError,'registry_member'):p.retained_capture(folder)

    def test_closed_owner_metadata_matches_its_exact_entry_and_limits(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);entry,result,_,_=owner_fixture(folder)
            self.assertEqual(p.owned(folder,entry,100,2,3)[0],result)

    def test_unclosed_or_failed_owner_metadata_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);entry,result,_,_=owner_fixture(folder)
            for change in ({'all_processes_closed':False},{'returncode':True},{'descendants_terminated':True}):
                write(folder/'result.json',dict(result,**change))
                with self.assertRaisesRegex(ValueError,'owned_job_closed'):p.owned(folder,entry,100,2,3)

    def test_changed_entry_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);entry,_,_,_=owner_fixture(folder);entry.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'entry_or_limits'):p.owned(folder,entry,100,2,3)

    def test_wrong_owner_limits_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);entry,_,_,_=owner_fixture(folder)
            with self.assertRaisesRegex(ValueError,'entry_or_limits'):p.owned(folder,entry,101,2,3)

    def test_creation_time_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);entry,result,_,_=owner_fixture(folder);result['process_times']['creation_filetime']='11';write(folder/'result.json',result)
            with self.assertRaisesRegex(ValueError,'entry_or_limits'):p.owned(folder,entry,100,2,3)

    def test_real_multi_frame_bytes_are_independently_rehashed(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);raw=bytes(range(256))*600;stored=framed.encoded_fixture(raw)
            artifact=framed.record('unit.csv.qcf1',raw,stored);(folder/artifact['path']).write_bytes(stored)
            write(folder/'study.json',{'artifacts':[artifact]})
            batch=p.c.b.h.load('aggregate_unit_batch',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
            actual=p.actual_fingerprints(folder,{'artifacts':[artifact]},None,batch)
            self.assertEqual(actual,[{'path':artifact['path'],'raw_bytes':len(raw),'raw_sha256':hashlib.sha256(raw).hexdigest()}])

    def test_changed_frame_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);raw=b'x'*80000;stored=framed.encoded_fixture(raw);artifact=framed.record('unit.csv.qcf1',raw,stored)
            (folder/artifact['path']).write_bytes(stored[:-1]);write(folder/'study.json',{'artifacts':[artifact]})
            batch=p.c.b.h.load('aggregate_unit_bad_frame',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
            with self.assertRaises((ValueError,RuntimeError)):p.actual_fingerprints(folder,{'artifacts':[artifact]},None,batch)

    def test_non_framed_payload_bytes_are_also_verified(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);raw=b'{"unit":true}';(folder/'unit.json').write_bytes(raw)
            artifact={'path':'unit.json','encoding':'identity','raw_bytes':len(raw),'raw_sha256':hashlib.sha256(raw).hexdigest(),
                'stored_bytes':len(raw),'stored_sha256':hashlib.sha256(raw).hexdigest()}
            write(folder/'study.json',{'artifacts':[artifact]})
            codec=p.c.b.h.load('aggregate_unit_codec',Path(__file__).with_name('Analyze-Server15CanonicalStudy.py'))
            batch=p.c.b.h.load('aggregate_unit_plain',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
            self.assertEqual(p.actual_fingerprints(folder,{'artifacts':[artifact]},codec,batch)[0]['raw_sha256'],artifact['raw_sha256'])

    def test_missing_artifact_is_rejected_before_hashing(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);write(folder/'study.json',{})
            batch=p.c.b.h.load('aggregate_unit_missing',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
            with self.assertRaises((ValueError,RuntimeError,OSError)):
                p.actual_fingerprints(folder,{'artifacts':[{'path':'missing','raw_bytes':1,'raw_sha256':'0'*64,'stored_bytes':1,'stored_sha256':'0'*64}]},None,batch)

    def test_metadata_size_limit_is_not_bypassed_by_a_small_stored_file(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);(folder/'unit.json').write_bytes(b'x')
            artifact={'path':'unit.json','encoding':'identity','raw_bytes':65*1024**2,'raw_sha256':'0'*64,
                'stored_bytes':1,'stored_sha256':hashlib.sha256(b'x').hexdigest()};write(folder/'study.json',{})
            batch=p.c.b.h.load('aggregate_unit_oversize',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
            with self.assertRaisesRegex(ValueError,'metadata_budget'):p.actual_fingerprints(folder,{'artifacts':[artifact]},None,batch)

    def test_new_reader_number_changes_only_analysis_namespace(self):
        name='p7wc-aaaaaaaa-unit-execution-01'
        self.assertNotEqual(runner.output_name(name,1),runner.output_name(name,2))

    def test_boolean_and_out_of_range_analysis_number_are_rejected(self):
        for number in (True,0,100):
            with self.assertRaises(ValueError):runner.output_name('p7wc-unit-execution-01',number)

    def test_unrelated_execution_namespace_is_rejected(self):
        with self.assertRaises(ValueError):runner.output_name('other',1)

    def test_real_SQLite_committed_analysis_metadata_is_rechecked(self):
        with tempfile.TemporaryDirectory() as d:
            pool,path,pointer,job=ledger(Path(d));p.accounted(pool,path,pointer,ROOT,'unit_analysis',job)

    def test_reserved_ticket_is_not_a_completed_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            pool,path,pointer,job=ledger(Path(d),False)
            with self.assertRaisesRegex(ValueError,'quantity_commit'):p.accounted(pool,path,pointer,ROOT,'unit_analysis',job)

    def test_wrong_source_or_case_cannot_borrow_committed_quantity(self):
        with tempfile.TemporaryDirectory() as d:
            pool,path,pointer,job=ledger(Path(d))
            for root,case in [('b'*40,'unit_analysis'),(ROOT,'other')]:
                with self.assertRaisesRegex(ValueError,'quantity_commit'):p.accounted(pool,path,pointer,root,case,job)

    def test_changed_actual_quantity_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            pool,path,pointer,job=ledger(Path(d));pointer=dict(pointer,total_bytes=124)
            with self.assertRaisesRegex(ValueError,'quantity_commit'):p.accounted(pool,path,pointer,ROOT,'unit_analysis',job)

    def test_changed_ledger_owner_nonce_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            pool,path,pointer,job=ledger(Path(d))
            with pool.transaction() as db:db.execute("UPDATE allocations SET owner_nonce='changed'")
            with self.assertRaisesRegex(ValueError,'quantity_commit'):p.accounted(pool,path,pointer,ROOT,'unit_analysis',job)

    def test_other_closed_reader_does_not_prove_this_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            pool,path,pointer,job=ledger(Path(d));job=dict(job,job_name='other')
            with self.assertRaisesRegex(ValueError,'analysis_quantity_closure'):p.accounted(pool,path,pointer,ROOT,'unit_analysis',job)

    def test_old_M4_or_partial_execution_report_is_not_P7_control(self):
        for value in ({'kind':'axone_native_group_control_execution','analysis_complete':True},
                      {'kind':'axone_robustness_control_execution','analysis_complete':False}):
            with self.assertRaisesRegex(ValueError,'real_complete_execution'):p.execution_report(value)


if __name__ == '__main__':
    unittest.main()
