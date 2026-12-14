"""Server-only checks against all ten actual recovered P4 parents and one direct audit."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from Scripts.StructTrain.AxoneTimeLearner import main_recovered_evaluation as r
import bind_main_axone_evaluation as binder
import main_evaluation_claim as claims


class RecoveredEvaluationParents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.source=Path(os.environ['AXONE_MAIN_PHASE_SOURCE_ROOT']).resolve(strict=True)
        cls.data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        cls.seal=r.h.load('recovered_eval_test_archive',cls.source/r.h.SCRIPTS/'Seal-Server15Attempt.py')
        cls.entries=r.collect(cls.source,cls.data,cls.seal,cls.data/r.recovered.ANALYSIS)
        cls.selected='axone_span25_c1000pf_ns_canonical_b128'

    def test_ten_original_training_outcomes_and_payloads_remain_distinct(self):
        self.assertEqual(len(self.entries),10)
        self.assertEqual(sum(v['binding']['training_complete']for v in self.entries.values()),6)
        for selected,entry in self.entries.items():
            binding=entry['binding'];training=json.loads(entry['training_raw']);archive=json.loads(entry['archive_raw'])
            self.assertEqual(training['run_id'],selected)
            self.assertEqual(training['state'],binding['training_state'])
            self.assertEqual(archive['lineage']['training_report_sha256'],r.h.sha(entry['training_raw']))
            self.assertFalse(archive['training_attested']);self.assertFalse(archive['dynamic_checkpoint'])

    def test_training_lineage_uses_original_train_and_its_readback(self):
        for entry in self.entries.values():
            b=entry['binding'];native,analysis=r.lineage_parents(b);e=b['recovery_evidence']
            self.assertEqual(native,e['original_native_pointer']['manifest_sha256'])
            self.assertEqual(analysis,e['original_readback_pointer']['manifest_sha256'])
            self.assertNotEqual(native,b['native_pointer']['manifest_sha256'])
            self.assertNotEqual(analysis,b['analysis_pointer']['manifest_sha256'])

    def test_p6_permanent_identity_anchors_the_original_training(self):
        b=self.entries[self.selected]['binding'];_,identity=claims.primary_identity(self.selected,b)
        self.assertEqual(identity['training_native_manifest_sha256'],b['recovery_evidence']['original_native_pointer']['manifest_sha256'])

    def test_reconstruction_manifest_cannot_replace_training_lineage(self):
        b=deepcopy(self.entries[self.selected]['binding'])
        b['recovery_evidence']['original_native_pointer']['manifest_sha256']=b['native_pointer']['manifest_sha256']
        with self.assertRaisesRegex(RuntimeError,'original_training_lineage_required'):r.lineage_parents(b)

    def test_actual_recovered_parent_passes_dispatch_resolution(self):
        b=self.entries[self.selected]['binding']
        actual=binder.bound_parent(self.source,self.data,self.selected,b,self.seal)
        self.assertEqual(actual['binding'],b);self.assertEqual(actual['parent']['case_id'],self.selected)

    def reject(self,mutate):
        b=deepcopy(self.entries[self.selected]['binding']);mutate(b)
        with self.assertRaisesRegex(RuntimeError,'bound_parent_changed'):
            r.resolve(self.source,self.data,self.seal,self.selected,b)

    def test_invalid_observation_cannot_be_promoted(self):
        self.reject(lambda b:b.update(training_complete=True,training_state='Exact'))

    def test_another_original_native_cannot_be_substituted(self):
        other=self.entries['axone_span25_c25pf_ns_canonical_b128']['binding']
        self.reject(lambda b:b['recovery_evidence'].update(original_native_pointer=other['recovery_evidence']['original_native_pointer']))

    def test_another_physical_archive_cannot_be_substituted(self):
        other=self.entries['axone_span25_c25pf_ns_canonical_b128']['binding']
        self.reject(lambda b:b.update(archive=other['archive']))

    def test_reconstruction_cannot_be_claimed_as_new_training(self):
        self.reject(lambda b:b['recovery_evidence'].update(new_training=True))

    def test_original_failure_cannot_be_promoted(self):
        self.reject(lambda b:b['recovery_evidence'].update(original_native_failure_promoted=True))

    def test_training_report_hash_cannot_change(self):
        self.reject(lambda b:b['training_report'].update(raw_sha256='0'*64))

    def test_unknown_provenance_is_rejected_before_archive_lookup(self):
        b=deepcopy(self.entries[self.selected]['binding']);b['provenance_kind']='pretend_recovery'
        with self.assertRaisesRegex(RuntimeError,'unknown_parent_provenance'):
            binder.bound_parent(self.source,self.data,self.selected,b,self.seal)

    def test_direct_auxiliary_parent_remains_unchanged(self):
        native=self.data/'Seals/am-e050760b-014-01/pointer.archive.json'
        analysis=self.data/'Seals/am-e050760b-014-01-analysis-02/pointer.archive.json'
        actual=binder.parent_binding(self.data,native,analysis,self.seal);b=actual['binding']
        self.assertEqual(b['training_state'],'InvalidObservation')
        self.assertNotIn('recovery_evidence',b)
        self.assertEqual(r.lineage_parents(b),(b['native_pointer']['manifest_sha256'],b['analysis_pointer']['manifest_sha256']))

    def test_fixture_contains_actual_metadata_but_no_model_payload(self):
        fixture=r.admission_fixture(self.data,self.entries)
        self.assertFalse(fixture['models_executed']);self.assertFalse(fixture['scientific_execution_authorized'])
        self.assertEqual(set(fixture['archive']),{'sha256','training_attested','dynamic_checkpoint'})
        self.assertLess(len(json.dumps(fixture).encode()),1024**2)


if __name__=='__main__':unittest.main(verbosity=2)
