"""Corruption checks against copied actual357 metadata; no neural model."""
import copy
import hashlib
import json
import os
from pathlib import Path
import unittest
import readiness21_stage_admission as p


class StageAdmission(unittest.TestCase):
    def setUp(self):
        root=Path(os.environ['AXONE_READINESS357_FIXTURES'])
        raw=(root/'node-stage-verification.json').read_bytes()
        self.stage=json.loads(raw)
        self.owner=json.loads((root/'node-stage-owner.json').read_bytes())
        self.reference=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    def test_actual_complete357_is_only_staging(self):
        self.assertEqual(p.validate(self.stage,self.owner,self.reference),self.stage['source_closure'])
        self.assertFalse(self.stage['native21_started'])
    def test_failed_or_force_closed_owner_is_not_admitted(self):
        for key,value in (('returncode',1),('descendants_terminated',True),('all_processes_closed',False)):
            owner=copy.deepcopy(self.owner);owner['owned_job'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):p.validate(self.stage,owner,self.reference)
    def test_stage_cannot_be_promoted_to_model_or_science(self):
        for key in ('models_executed','native21_started','full_P8_accepted','scientific_numeric_equivalence_attested'):
            stage=copy.deepcopy(self.stage);stage[key]=True
            with self.subTest(key=key),self.assertRaises(ValueError):p.validate(stage,self.owner,self.reference)
    def test_other_index_or_truncated_inventory_is_rejected(self):
        for key,value in (('index_record',dict(bytes=1,sha256='f'*64)),('copied_files',113542),('copied_bytes',1)):
            stage=copy.deepcopy(self.stage);stage[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):p.validate(stage,self.owner,self.reference)
    def test_dirty_or_old_compiled_sdk_is_rejected(self):
        for key in ('root','Rdk','Libraries/Nmsdk-PulseLib'):
            stage=copy.deepcopy(self.stage);stage['source_closure'][key]['status']=' M changed'
            with self.subTest(key=key),self.assertRaises(ValueError):p.validate(stage,self.owner,self.reference)
    def test_record_substitution_or_original_failure_promotion_is_rejected(self):
        with self.assertRaises(ValueError):p.validate(self.stage,self.owner,dict(bytes=1,sha256='e'*64))
        stage=copy.deepcopy(self.stage);stage['recovered_bundle_provenance']['original_preparation_complete']=True
        with self.assertRaises(ValueError):p.validate(stage,self.owner,self.reference)


if __name__=='__main__':unittest.main()
