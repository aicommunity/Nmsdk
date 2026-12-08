"""Publication fixtures are synthetic and never produce an archive or marker."""
import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import accounted_parent_publication as p
import accounted_parent_catalog as catalogue


def fixture():
    reference=dict(kind=catalogue.REFERENCE,schema_version=1,parent_count=310,complete_numeric_parent_count=300,
        partial_numeric_parent_count=10,p6_full_numeric_completion=False,original_runtime_uncertainty_preserved=True,
        reader_producer_root='a'*40,pointer=dict(archive_relative='Seals/unit/pointer.archive.json',bytes=1,sha256='b'*64,manifest_sha256='c'*64))
    record=dict(bytes=100,sha256='d'*64)
    job=dict(kind='axone_windows_owned_worker_result',schema_version=1,ownership_scope='bound_windows_worker_job',
        execution='completed',validity='valid',returncode=0,all_processes_closed=True,descendants_terminated=False)
    owner=dict(kind='axone_accounted_parent_publication_owner',complete=True,finished=True,owned_job=job,
        producer_root='a'*40,worker_verification=record)
    proof=dict(complete=True,finished=True,producer_root='a'*40,draft_reference_record=record,parent_count=310,
        complete_numeric_parent_count=300,partial_numeric_parent_count=10,models_executed=False,compiler_executed=False,
        training_repeated=False,p6_full_numeric_completion=False,scientific_matrix_complete=False,p7_computations_executed=False,
        selected_parent_still_requires_full_archive_verification=True,global_parent_catalog_admitted=True)
    settlement=dict(exceeded_reservation=False,over_capacity=False,native_execution_attested=False)
    return [reference,record,owner,copy.deepcopy(record),proof,copy.deepcopy(record),settlement]


class Publication(unittest.TestCase):
    def test_01_marker_keeps_analysis_and_science_separate(self):
        value=p.publication(*fixture());self.assertTrue(value['complete']);self.assertTrue(value['all310_parent_models_accounted'])
        self.assertFalse(value['scientific_matrix_complete']);self.assertTrue(value['publication_is_not_scientific_P7_admission'])

    def test_02_open_failed_or_forced_reader_cannot_publish(self):
        for change in (dict(all_processes_closed=False),dict(returncode=1),dict(returncode=True),dict(schema_version=True),dict(descendants_terminated=True),dict(validity='invalid')):
            values=fixture();values[2]['owned_job'].update(change)
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'natural_closed_collector_required'):p.publication(*values)

    def test_03_parent_owner_or_proof_cannot_be_substituted(self):
        for index,key,value in ((2,'producer_root','b'*40),(4,'producer_root','b'*40),(2,'worker_verification',dict(bytes=200,sha256='e'*64))):
            values=fixture();values[index][key]=value
            with self.subTest(index=index),self.assertRaisesRegex(ValueError,'same_real_collector_and_reference'):p.publication(*values)

    def test_04_incomplete_count_or_different_reference_digest_refused(self):
        for change in (dict(parent_count=210),dict(partial_numeric_parent_count=0),dict(draft_reference_record=dict(bytes=100,sha256='e'*64))):
            values=fixture();values[4].update(change)
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'same_real_collector_and_reference'):p.publication(*values)

    def test_05_scientific_or_training_promotion_refused(self):
        for key in ('models_executed','compiler_executed','training_repeated','p6_full_numeric_completion','scientific_matrix_complete','p7_computations_executed'):
            values=fixture();values[4][key]=True
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'metadata_only_not_scientific_promotion'):p.publication(*values)

    def test_06_capacity_without_closed_analysis_settlement_refused(self):
        for key in ('over_capacity','exceeded_reservation','native_execution_attested'):
            values=fixture();values[6][key]=True
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'closed_analysis_capacity_required'):p.publication(*values)

    def test_07_large_boolean_or_malformed_file_records_refused(self):
        for record in (dict(bytes=2**20+1,sha256='a'*64),dict(bytes=True,sha256='a'*64),dict(bytes=1,sha256='bad')):
            values=fixture();values[1]=record
            with self.subTest(record=record),self.assertRaisesRegex(ValueError,'bounded_file_record'):p.publication(*values)

    def test_08_publication_does_not_mutate_input_evidence(self):
        values=fixture();before=copy.deepcopy(values);published=p.publication(*values)
        published['reference']['pointer']['sha256']='e'*64;self.assertEqual(values,before)

    def test_09_small_json_refuses_large_metadata_before_parse(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'large.json';path.write_bytes(b' '*(2**20+1))
            with self.assertRaisesRegex(ValueError,'small_metadata_only'):p.small_json(path)

    def test_10_original_handle_has_query_and_sync_rights_only(self):
        backend=Mock();backend.identity.return_value=dict(creation_filetime='1234',executable='unit-python.exe')
        kernel=SimpleNamespace(OpenProcess=Mock(return_value=100))
        handle,identity=p.open_original(backend,kernel,7,'1234')
        kernel.OpenProcess.assert_called_once_with(0x101000,False,7);backend.close.assert_not_called()
        self.assertEqual(handle,100);self.assertEqual(identity['pid'],7)

    def test_11_reused_pid_is_rejected_and_its_handle_closed(self):
        backend=Mock();backend.identity.return_value=dict(creation_filetime='different',executable='unit-python.exe')
        with self.assertRaisesRegex(ValueError,'original_authority_creation'):p.open_original(backend,SimpleNamespace(OpenProcess=Mock(return_value=100)),7,'1234')
        backend.close.assert_called_once_with(100)

    def test_12_query_failure_closes_handle_without_termination(self):
        backend=Mock();backend.identity.side_effect=PermissionError('declared fixture query denial')
        with self.assertRaises(PermissionError):p.open_original(backend,SimpleNamespace(OpenProcess=Mock(return_value=100)),7,'1234')
        backend.close.assert_called_once_with(100)


if __name__=='__main__':unittest.main()
