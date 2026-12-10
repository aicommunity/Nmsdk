"""Readiness counts physical primary models, never success labels or controls."""
from pathlib import Path
from unittest.mock import Mock,patch
import unittest
from Scripts.StructTrain.TimeLearner.dendr_condition_requests import load_matrix
from Scripts.StructTrain.TimeLearner import dendr_global_lock_readiness as gate

class GlobalLockReadiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix=load_matrix(Path(__file__).resolve().parents[4])
        cls.required=gate.locking.required_primary_conditions(cls.matrix)
        cls.rows=[dict(condition_id=i,frequency_hz=2000 if c['receiver_capacity_f']==1e-9 else 20000)
            for i,c in cls.required.items()]

    def test_all_160_required_even_if_available_models_have_good_labels(self):
        r=gate.coverage(self.matrix,self.rows[:159]);self.assertFalse(r['metadata_coverage_complete'])
        self.assertEqual(len(r['missing_primary_comparison_models']),1)
        self.assertFalse(r['Test_authorized'])

    def test_20000_control_cannot_replace_missing_2000_primary(self):
        rows=[dict(r) for r in self.rows];row=next(r for r in rows if r['frequency_hz']==2000)
        row['frequency_hz']=20000;r=gate.coverage(self.matrix,rows)
        self.assertEqual(r['present_primary_comparison_models'],159)
        self.assertFalse(r['metadata_coverage_complete'])

    def test_complete_metadata_does_not_authorize_Test(self):
        r=gate.coverage(self.matrix,self.rows);self.assertTrue(r['metadata_coverage_complete'])
        self.assertFalse(r['Test_authorized']);self.assertFalse(r['global_lock_published'])
        self.assertFalse(r['full_scientific_source_joins_performed'])

    def test_duplicate_models_are_rejected(self):
        with self.assertRaisesRegex(Exception,'duplicate_frequency_model'):
            gate.coverage(self.matrix,self.rows+[self.rows[0]])

    def test_unowned_or_insufficient_Main_prohibits_all_readers(self):
        for owned in [dict(state='released',demands=dict(slots=1,memory_bytes=8*gate.GIB)),
            dict(state='held',demands=dict(slots=0,memory_bytes=8*gate.GIB)),
            dict(state='held',demands=dict(slots=1,memory_bytes=gate.GIB))]:
            main=Mock();main.owned_lease.return_value=owned
            with (patch.object(gate.sys,'platform','linux'),patch.object(gate,'inspect') as reader,
                patch.object(gate.locking,'publish_lock') as publisher):
                with self.assertRaisesRegex(Exception,'positive_owned_Main'):
                    gate.publish_guarded(None,self.matrix,[],None,'fixture',main,dict(token='owned-token'))
                reader.assert_not_called();publisher.assert_not_called()

    def test_missing_inventory_prohibits_full_scientific_reader(self):
        main=Mock();main.owned_lease.return_value=dict(state='held',demands=dict(slots=1,memory_bytes=8*gate.GIB))
        with patch.object(gate.sys,'platform','linux'),patch.object(gate,'inspect',return_value=dict(metadata_coverage_complete=False)),patch.object(gate.locking,'publish_lock') as publisher:
            with self.assertRaisesRegex(Exception,'comparison_inventory_incomplete'):
                gate.publish_guarded(None,self.matrix,[],None,'fixture',main,dict(token='owned-token'))
            publisher.assert_not_called();main.heartbeat.assert_not_called()
