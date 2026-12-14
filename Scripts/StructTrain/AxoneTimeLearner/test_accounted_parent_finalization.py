"""Synthetic document fixtures only; no terminal authority or parent is invented."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

import accounted_parent_catalog as a
import accounted_parent_collection as collection
import accounted_parent_finalization as final
import test_accounted_parent_catalog as fixture
import test_peer_main_pipeline_queue as scheduling_fixture


class Finalization(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.AccountedCatalogue.setUpClass();queue,owner,plan=fixture.terminal()
        cls.documents=dict(queue=queue,owner=owner,plan=plan,
            authority_source=dict(root_commit=a.AUTHORITY,files=[dict(name='Run-Server15PeerMainClosedReaderQueue.py',**a.AUTHORITY_ENTRY)]),
            authority_qualification=dict(producer_root=a.AUTHORITY,complete=True,tests=dict(tests_run=18,failures=0,errors=0,skipped=0)),
            authority_qualification_owner=dict(complete=True,owned_job=scheduling_fixture.job(),verification=dict(bytes=1,sha256='a'*64)))
        cls.controls={key:dict(path=str(path),bytes=1,sha256='a'*64) for key,path in a.CONTROL_PATHS.items()}
        cls.progress=collection.progress(fixture.AccountedCatalogue.fixture['parents'],queue)

    def compose(self,progress=None,documents=None,controls=None):
        return final.compose(progress if progress is not None else self.progress,
            documents if documents is not None else self.documents,controls if controls is not None else self.controls,'b'*40,'c'*64)

    def read_controls(self,documents=None,controls=None):
        documents=documents if documents is not None else self.documents
        reverse={str(path):key for key,path in a.CONTROL_PATHS.items()}
        with patch.object(a.legacy,'record',return_value=dict(bytes=1,sha256='a'*64)),\
             patch.object(a,'read',side_effect=lambda path,maximum:documents[reverse[str(path)]]):
            return a.read_controls(controls if controls is not None else self.controls)

    def test_01_complete310_preserves300_numeric_and10_partial(self):
        value=self.compose();self.assertEqual(a.inventory(value)['parents'],310)
        self.assertEqual(value['complete_numeric_parent_count'],300);self.assertEqual(value['partial_numeric_parent_count'],10)
        self.assertFalse(value['p6_full_numeric_completion']);self.assertFalse(value['global_P7_dispatch_admitted'])

    def test_02_composition_copies_all_original_rows_without_mutating_progress(self):
        before=copy.deepcopy(self.progress);value=self.compose();self.assertEqual(value['parents'],before['parents'])
        value['parents'][0]['calibration']['threshold']=999
        self.assertEqual(self.progress,before)

    def test_03_partial210_and_nonempty_pending_refuse_finalization(self):
        for change in (dict(ready_parent_count=210),dict(pending_parent_ids=['missing']),dict(observed_main_queue_finished=False)):
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'all310_actual_metadata_required'):
                self.compose(dict(self.progress,**change))

    def test_04_live_authority_is_rejected_before_collector_access(self):
        with patch.object(a,'read_controls',side_effect=ValueError('actual authority still live')),patch.object(collection,'collect_ready') as collect:
            with self.assertRaisesRegex(ValueError,'authority still live'):final.collect(object(),self.controls,{},'b'*40,'c'*64)
            collect.assert_not_called()

    def test_05_actual_control_reader_rejects_live_queue(self):
        documents=copy.deepcopy(self.documents);documents['queue']['finished']=False
        with self.assertRaisesRegex(ValueError,'exhausted_actual319_required'):self.read_controls(documents)

    def test_06_forced_or_success_relabelled_original_owner_refused(self):
        for change in (dict(descendants_terminated=True),dict(returncode=0)):
            documents=copy.deepcopy(self.documents);documents['owner']['owned_job'].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):self.read_controls(documents)

    def test_07_test_unknown_counts_or_runtime_cannot_be_promoted(self):
        progress=copy.deepcopy(self.progress)
        partial=next(r for r in progress['parents'] if r['evidence_kind']=='retained_postcal_partial')
        partial['independent_counts']=dict(TP=0,FN=0,FP=0,TN=0)
        with self.assertRaises(ValueError):self.compose(progress)

    def test_08_progress_cannot_claim_science_or_full_numeric_completion(self):
        for key in ('all_parent_models_accounted','p6_full_numeric_completion','p7_matrix_admitted','training_repeated','scientific_matrix_complete'):
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unpromoted_source_progress'):
                self.compose(dict(self.progress,**{key:True}))

    def test_09_control_path_substitution_is_rejected_before_reading(self):
        controls=copy.deepcopy(self.controls);controls['queue']['path']='C:/other/result.json'
        with patch.object(a,'read') as read:
            with self.assertRaisesRegex(ValueError,'exact319_control_path'):a.read_controls(controls)
            read.assert_not_called()

    def test_10_missing_or_additional_control_refused(self):
        for controls in ({k:v for k,v in self.controls.items() if k!='owner'},dict(self.controls,extra={})):
            with self.subTest(controls=controls),self.assertRaisesRegex(ValueError,'actual_control_inventory'):self.read_controls(controls=controls)

    def test_11_qualified_terminal_fixture_retains_negative_owner(self):
        documents=self.read_controls()
        self.assertFalse(documents['owner']['complete']);self.assertEqual(documents['owner']['owned_job']['returncode'],1)

    def test_12_source_qualification_is_required(self):
        documents=copy.deepcopy(self.documents);documents['authority_qualification']['tests']['tests_run']=17
        with self.assertRaisesRegex(ValueError,'actual319_source_qualification'):self.read_controls(documents)

    def test_13_controls_changed_during_collection_refuse_output(self):
        changed=copy.deepcopy(self.documents);changed['queue']['phase']='substituted'
        with patch.object(a,'read_controls',side_effect=[self.documents,changed]),patch.object(collection,'collect_ready',return_value=self.progress):
            with self.assertRaisesRegex(ValueError,'closed_controls_changed_during_collection'):
                final.collect(object(),self.controls,{},'b'*40,'c'*64)

    def test_14_collection_rechecks_controls_and_requires_all310_rows(self):
        with patch.object(a,'read_controls',side_effect=[self.documents,self.documents]) as read,patch.object(collection,'collect_ready',return_value=self.progress) as collect:
            value=final.collect('collector',self.controls,'local','b'*40,'c'*64)
            self.assertEqual(read.call_count,2);collect.assert_called_once_with('collector',self.documents['queue'],'local')
            self.assertTrue(value['all_parent_models_accounted']);self.assertFalse(value['p7_matrix_admitted'])


if __name__=='__main__':unittest.main()
