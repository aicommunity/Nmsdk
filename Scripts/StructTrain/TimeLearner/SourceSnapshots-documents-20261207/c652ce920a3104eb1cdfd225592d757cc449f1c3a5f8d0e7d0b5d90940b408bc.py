"""Read the bounded A8-H1 native corpus; never invent a physical model."""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

from ..domain_evidence import audit_resistance_domain
from ..native_evidence import EvidenceError
from ..native_model_spec import validate_model_spec


class NativeInhibitionOwnershipEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get('TIMELEARNER_INHIBITION_OWNERSHIP_NATIVE')
        if not value:
            raise unittest.SkipTest('requires the real12-case A8-H1 native output')
        root = Path(value)
        models = list(root.glob('*mixed_policy_roundtrip_model_spec3.json'))
        if len(models) != 1:
            raise RuntimeError('missing or duplicate actual schema3 native roundtrip')
        cls.model = json.loads(models[0].read_bytes())
        cls.domains = [json.loads(p.read_bytes()) for p in root.glob('*mixed*_domain.json')]
        if len(cls.domains) != 6:
            raise RuntimeError('requires five Rs ownership cases and one shared-bank case')

    def test_actual_roundtrip_schema_and_explicit_dependencies(self):
        self.assertEqual(validate_model_spec(self.model), 3)
        self.assertEqual({r['resistance_policy'] for r in self.model['inhibition']},
                         {'fixed', 'follow_input_ratio'})

    def test_unknown_missing_or_contradictory_rule_cannot_be_ignored(self):
        for mutation in ('unknown', 'missing', 'extra', 'fixed_ratio', 'follow_null', 'follow_boolean',
                         'follow_zero', 'follow_nan', 'downgrade'):
            bad = deepcopy(self.model)
            fixed, follow = bad['inhibition']
            if mutation == 'unknown':fixed['resistance_policy'] = 'all_follow'
            elif mutation == 'missing':fixed.pop('resistance_policy')
            elif mutation == 'extra':fixed['unrecognized_factor'] = True
            elif mutation == 'fixed_ratio':fixed['input_resistance_ratio'] = .5
            elif mutation == 'follow_null':follow['input_resistance_ratio'] = None
            elif mutation == 'follow_boolean':follow['input_resistance_ratio'] = True
            elif mutation == 'follow_zero':follow['input_resistance_ratio'] = 0
            elif mutation == 'follow_nan':follow['input_resistance_ratio'] = float('nan')
            else:bad['schema_version'] = 2
            with self.subTest(mutation=mutation), self.assertRaises(EvidenceError):
                validate_model_spec(bad)

    def test_all_actual_domain_coefficients_and_shared_constraint(self):
        for domain in self.domains:
            with self.subTest(revision=domain['preview_model_revision']):
                self.assertTrue(audit_resistance_domain(domain)['physics_verified'])
        shared = [d for d in self.domains if d['schema_version'] == 4]
        self.assertEqual(len(shared), 1)
        self.assertTrue(shared[0]['locked_by_shared_bank'])
        self.assertEqual(shared[0]['minimum_resistance'], shared[0]['maximum_resistance'])

    def test_erasing_fixed_constraint_does_not_unlock_the_real_bank(self):
        sample = next(d for d in self.domains if d['schema_version'] == 4)
        for mutation in ('remove', 'false', 'boolean_type', 'downgrade'):
            bad = deepcopy(sample)
            constraint = next(c for c in bad['controls'] if c['fixed_resistance'])
            if mutation == 'remove':constraint.pop('fixed_resistance')
            elif mutation == 'false':constraint['fixed_resistance'] = False
            elif mutation == 'boolean_type':constraint['fixed_resistance'] = 1
            else:bad['schema_version'] = 2
            with self.subTest(mutation=mutation), self.assertRaises(EvidenceError):
                audit_resistance_domain(bad)
