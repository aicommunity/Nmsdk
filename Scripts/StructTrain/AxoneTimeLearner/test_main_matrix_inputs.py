"""Resigned semantic mutations of the generated 780-condition input layer."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_main_matrix_inputs as audit


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


class MainMatrixInputAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['AXONE_MAIN_INPUT_ROOT']).resolve()
        cls.source = Path(os.environ['AXONE_MAIN_SOURCE_ROOT']).resolve()
        cls.manifest = json.loads(audit.raw(cls.root/audit.MANIFEST))
        cls.originals = {r['workspace_path']: audit.raw(cls.root/r['workspace_path'])
                         for r in cls.manifest['cases']+cls.manifest['corpora']}
        cls.originals[audit.MANIFEST] = audit.raw(cls.root/audit.MANIFEST)

    def check_mutant(self, predicate, change, reason):
        manifest = deepcopy(self.manifest); replacements = {}
        record = next(r for r in manifest['cases'] if predicate(json.loads(self.originals[r['workspace_path']])))
        value = json.loads(self.originals[record['workspace_path']]); change(value)
        value.pop('input_fingerprint_sha256')
        value['input_fingerprint_sha256'] = audit.fingerprint(value)
        payload = encoded(value); replacements[record['workspace_path']] = payload
        record.update(canonical_lf_bytes=len(payload), canonical_lf_sha256=audit.sha(payload))
        replacements[audit.MANIFEST] = encoded(manifest)
        self.reject(replacements, reason)

    def reject(self, replacements, reason):
        real = audit.raw

        def read(path):
            if path.is_relative_to(self.root):
                name = path.relative_to(self.root).as_posix()
                if name in replacements:
                    return replacements[name]
                if name in self.originals:
                    return self.originals[name]
            return real(path)

        with patch.object(audit, 'raw', side_effect=read), self.assertRaisesRegex(ValueError, reason):
            audit.audit(self.root, self.source)

    def test_actual_780_inputs_and_all_corpus_rows(self):
        result = audit.audit(self.root, self.source)
        self.assertEqual((result['conditions_verified'], result['canonical'], result['heterogeneous']), (780, 180, 600))
        self.assertEqual(result['per_method'], dict(classic=260, branch=260, axone=260))

    def test_missing_condition_cannot_hide_behind_a_valid_manifest(self):
        m = deepcopy(self.manifest); m['cases'].pop()
        self.reject({audit.MANIFEST: encoded(m)}, 'missing_conditions')

    def test_aliasing_of_branch_logical_inputs_is_not_hidden(self):
        self.check_mutant(lambda c: c['method'] == 'branch' and c['initial_state']['seed_index'] is None,
            lambda c: c['initial_state'].update(physical_receiving_banks=4), 'hidden_bank_alias')

    def test_censored_measured_point_is_not_an_initialization(self):
        self.check_mutant(lambda c: c['receiver_capacity_f'] == 1e-9,
            lambda c: c['initial_state']['measured_mapping'][0].update(measured_m1_point_id='length256_c1000pf'),
            'censored_or_wrong_capacity_map')

    def test_delay_parameter_must_survive_the_native_floor(self):
        self.check_mutant(lambda c: c['method'] == 'axone',
            lambda c: c['initial_state']['measured_mapping'][0].update(axone_delay1_s=39/20000),
            'native_delay_tick_encoding')

    def test_budget_cannot_be_increased_by_a_resigned_source(self):
        self.check_mutant(lambda c: c['initial_state']['seed_index'] is None,
            lambda c: c['training'].update(maximum_actual_presentations=129), 'training_budget')

    def test_input_declaration_is_not_a_completed_experiment(self):
        self.check_mutant(lambda c: True, lambda c: c.update(models_executed=True), 'false_execution_claim')

    def test_test_threshold_cannot_be_retuned(self):
        self.check_mutant(lambda c: True,
            lambda c: c['evaluation'].update(threshold_frozen_before_test=False), 'evaluation_protocol_changed')

    def test_previous_test_patterns_are_excluded_even_after_resigning_all_dependents(self):
        m = deepcopy(self.manifest); record = m['corpora'][0]
        corpus = json.loads(self.originals[record['workspace_path']])
        name = f"{audit.BASE}/P6/common-inputs-v1/span{corpus['nominal_span_ms']}_f20000.json"
        old = json.loads(audit.raw(self.source/name))
        corpus['calibration_foils'][0] = old['independent_test_foils'][0]
        payload = encoded(corpus); replacements = {record['workspace_path']: payload}
        record.update(canonical_lf_bytes=len(payload), canonical_lf_sha256=audit.sha(payload))
        for case_record in m['cases']:
            case = json.loads(self.originals[case_record['workspace_path']])
            if case['nominal_span_ms'] != corpus['nominal_span_ms']:
                continue
            case['corpus_record'] = record; case.pop('input_fingerprint_sha256')
            case['input_fingerprint_sha256'] = audit.fingerprint(case)
            data = encoded(case); replacements[case_record['workspace_path']] = data
            case_record.update(canonical_lf_bytes=len(data), canonical_lf_sha256=audit.sha(data))
        replacements[audit.MANIFEST] = encoded(m)
        self.reject(replacements, 'prior_or_duplicate_cal_test_pattern')


if __name__ == '__main__':
    unittest.main(verbosity=2)
