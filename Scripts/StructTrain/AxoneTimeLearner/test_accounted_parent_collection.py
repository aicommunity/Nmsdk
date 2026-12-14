"""Pure progress-snapshot faults; no synthetic snapshot can authorize Native."""
import copy
import unittest

import accounted_parent_collection as collection
import test_accounted_parent_catalog as base


class CollectionProgress(unittest.TestCase):
    @classmethod
    def setUpClass(cls):base.AccountedCatalogue.setUpClass();cls.rows = base.AccountedCatalogue.fixture['parents']

    def test_partial_snapshot_lists_every_pending_original_model(self):
        rows = copy.deepcopy(self.rows[:210]);before = copy.deepcopy(rows)
        result = collection.progress(rows,dict(finished=False))
        self.assertEqual((result['ready_parent_count'],len(result['pending_parent_ids'])),(210,100))
        self.assertEqual(set(result['pending_parent_ids']),set(collection.catalogue.expected_parents())-{r['model_id'] for r in rows})
        self.assertFalse(result['all_parent_models_accounted']);self.assertFalse(result['p7_matrix_admitted'])
        self.assertEqual(rows,before)

    def test_zero_or310_metadata_rows_do_not_claim_native_admission(self):
        for rows in ([],self.rows):
            value = collection.progress(rows,dict(finished=False))
            self.assertFalse(value['all_parent_models_accounted']);self.assertFalse(value['p6_full_numeric_completion'])
            self.assertFalse(value['p7_matrix_admitted']);self.assertFalse(value['p7_computations_executed'])

    def test_duplicate_or_unknown_parent_refused(self):
        for mode in ('duplicate','unknown'):
            rows = copy.deepcopy(self.rows[:2])
            if mode=='duplicate':rows[1]=rows[0]
            else:rows[1]['model_id']='unregistered'
            with self.subTest(mode=mode),self.assertRaises(ValueError):collection.progress(rows,dict(finished=False))


if __name__ == '__main__':unittest.main()
