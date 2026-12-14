"""State declaration corruption checks, including the actual closed audit355."""
import copy
import hashlib
import json
import os
from pathlib import Path
import unittest

import retained_postcal_state as p


def fixture():
    record = lambda path: dict(path=path, bytes=100, sha256='1'*64)
    ref = dict(producer_root=p.AUDITOR,
        owner=record(r'C:\Projects\nmsdk-axone-control\retained-postcal355-owner-01\result.json'),
        proof=record(p.DATA + r'\Reviews\retained-postcal355-01\verification.json'))
    owner = dict(kind='axone_retained_postcal355_owner', producer_root=p.AUDITOR,
        finished=True, complete=True, stop_reason=None, models_executed=False,
        numeric_trace_audit_repeated=False, p7_parent_admitted=False,
        verification=copy.deepcopy(ref['proof']),
        owned_job=dict(execution='completed', validity='valid', returncode=0,
            all_processes_closed=True, descendants_terminated=False,
            process_times=dict(creation_filetime='100', exit_filetime='200')))
    rows = []
    for ordinal, name in enumerate(p.CASES, 60):
        row = dict(ordinal=ordinal, case_id=name, frozen_postcal_documents_verified=True,
            calibration_measurements_verified=True, training_complete=True,
            training_native_execution_verified=True, original_runtime_uncertainty_preserved=True,
            calibration=dict(state='NoMeasuredGap', confirmed=False, threshold=1.),
            original_complete_numeric_windows=198, original_missing_windows=85,
            original_reconstruction_field='explicit_false',
            original_rejected_windows=[], original_clock_gaps=[],
            original_native_pointer=record(p.DATA + r'\Seals\native\pointer.archive.json'),
            existing_numeric_pointer=record(p.DATA + r'\Seals\analysis\pointer.archive.json'),
            existing_numeric_result=record(p.DATA + r'\Reviews\partial\result.json'),
            original_native_job_record=record(p.DATA + r'\NativeChecks\native\process\result.json'),
            artifacts={name: dict(path=name+'.zlib', encoding='qt-qcompress-zlib-v1',
                raw_bytes=2458363 if name=='evaluation-archive.json' else 500,
                stored_bytes=100, raw_sha256='2'*64, stored_sha256='3'*64) for name in p.ARTIFACTS})
        row.update({name: False for name in p.FALSE_FIELDS})
        rows.append(row)
    proof = dict(kind='axone_retained_postcal_documents_audit', schema_version=1,
        finished=True, complete=True, compiled_sdk_unchanged=True, models_executed=False,
        numeric_trace_audit_repeated=False, p7_parent_admitted=False,
        full_p6_test_attested=False, full_p7_scope_parents=310,
        full_p7_scope_batches=16740, cases=rows)
    return owner, proof, ref


class PostCalState(unittest.TestCase):
    def reject(self, change):
        values=fixture(); change(*values)
        with self.assertRaises((ValueError, KeyError)):
            p.audit(*values)

    def test_01_declaration_preserves_incomplete_original(self):
        owner,proof,ref=fixture(); rows=p.audit(owner,proof,ref)
        value=p.state(ref,rows[0])
        self.assertEqual(value['restoration'],'persistent_parameters_into_reset_dynamics')
        for key in ('dynamic_checkpoint','classifier_accepted_before_test','actual_cold_import_verified',
                    'original_p6_native_execution_verified','original_p6_complete_test_attested',
                    'p7_parent_admitted','new_p7_native_authorized','global_p7_catalog_supplied'):
            self.assertIs(value[key],False)

    def test_02_all_ten_states_keep_exact_identity(self):
        owner,proof,ref=fixture()
        states=[p.state(ref,r) for r in p.audit(owner,proof,ref)]
        self.assertEqual([s['model_id'] for s in states],list(p.CASES))
        self.assertEqual([s['ordinal'] for s in states],list(range(60,70)))
        self.assertTrue(all(s['span_ms']==200 and s['frequency_hz']==20000 for s in states))

    def test_03_wrong_or_duplicate_case_is_rejected(self):
        self.reject(lambda o,v,r:v['cases'][0].update(case_id=p.CASES[1]))
        self.reject(lambda o,v,r:v['cases'][0].update(ordinal=True))

    def test_04_confirmed_calibration_cannot_be_substituted(self):
        self.reject(lambda o,v,r:v['cases'][0]['calibration'].update(confirmed=True))
        self.reject(lambda o,v,r:v['cases'][0]['calibration'].update(threshold=.5))

    def test_05_missing_original_runtime_uncertainty_is_rejected(self):
        self.reject(lambda o,v,r:v['cases'][0].update(original_runtime_uncertainty_preserved=False))

    def test_06_full_original_test_or_classifier_promotion_is_rejected(self):
        for key in p.FALSE_FIELDS:
            with self.subTest(field=key):
                self.reject(lambda o,v,r:v['cases'][0].update({key:True}))

    def test_07_forced_or_failed_job_is_rejected(self):
        self.reject(lambda o,v,r:o['owned_job'].update(descendants_terminated=True))
        self.reject(lambda o,v,r:o['owned_job'].update(returncode=1))
        self.reject(lambda o,v,r:o['owned_job'].update(returncode=False))

    def test_08_open_job_or_missing_exit_is_rejected(self):
        self.reject(lambda o,v,r:o['owned_job'].update(all_processes_closed=False))
        self.reject(lambda o,v,r:o['owned_job']['process_times'].pop('exit_filetime'))

    def test_09_failed_or_incomplete_audit_is_rejected(self):
        self.reject(lambda o,v,r:o.update(complete=False))
        self.reject(lambda o,v,r:v.update(finished=False))
        self.reject(lambda o,v,r:v.update(compiled_sdk_unchanged=False))

    def test_10_other_auditor_and_wrong_proof_record_are_rejected(self):
        self.reject(lambda o,v,r:o.update(producer_root='a'*40))
        self.reject(lambda o,v,r:o['verification'].update(sha256='b'*64))

    def test_11_missing_case_or_changed_full_scope_is_rejected(self):
        self.reject(lambda o,v,r:v['cases'].pop())
        self.reject(lambda o,v,r:v.update(full_p7_scope_parents=300))
        self.reject(lambda o,v,r:v.update(full_p7_scope_batches=16200))

    def test_12_model_execution_cannot_be_hidden_in_audit(self):
        self.reject(lambda o,v,r:v.update(models_executed=True))
        self.reject(lambda o,v,r:o.update(numeric_trace_audit_repeated=True))

    def test_13_artifact_alias_and_unknown_encoding_are_rejected(self):
        self.reject(lambda o,v,r:v['cases'][0]['artifacts']['corpus.json'].update(path='../corpus.json'))
        self.reject(lambda o,v,r:v['cases'][0]['artifacts']['corpus.json'].update(encoding='unknown'))

    def test_14_budget_and_identity_encoding_are_checked(self):
        self.reject(lambda o,v,r:v['cases'][0]['artifacts']['corpus.json'].update(raw_bytes=64*1024**2+1))
        owner,proof,ref=fixture(); a=proof['cases'][0]['artifacts']['corpus.json']
        a.update(path='corpus.json',encoding='identity',raw_bytes=100,stored_bytes=100)
        with self.assertRaisesRegex(ValueError,'identity_artifact_record'):p.audit(owner,proof,ref)

    def test_15_outside_pointer_and_invalid_digest_are_rejected(self):
        self.reject(lambda o,v,r:v['cases'][0]['original_native_pointer'].update(path=r'C:\other\pointer.json'))
        self.reject(lambda o,v,r:v['cases'][0]['existing_numeric_result'].update(sha256='A'*64))

    def test_16_partial_window_partition_is_exact_and_typed(self):
        self.reject(lambda o,v,r:v['cases'][0].update(original_missing_windows=0))
        self.reject(lambda o,v,r:v['cases'][0].update(original_complete_numeric_windows=True))
        self.reject(lambda o,v,r:v['cases'][0].update(original_missing_windows=84))

    def test_17_case062_gaps_and_rejected_windows_are_preserved(self):
        owner,proof,ref=fixture(); row=proof['cases'][2]
        row['original_rejected_windows']=[dict(id='test182'),dict(id='test190')]
        row['original_clock_gaps']=[dict(id='test182',reason='fixture_gap')]
        value=p.state(ref,row)
        self.assertEqual(value['original_rejected_windows'],row['original_rejected_windows'])
        self.assertEqual(value['original_clock_gaps'],row['original_clock_gaps'])

    def test_18_factories_do_not_modify_their_inputs(self):
        values=fixture(); original=copy.deepcopy(values);p.audit(*values)
        value=p.state(values[2],values[1]['cases'][0]);value['audit_reference']['producer_root']='b'*40
        self.assertEqual(values,original)

    def test_19_declaration_preserves_compressed_and_raw_record(self):
        owner,proof,ref=fixture(); row=proof['cases'][0];value=p.state(ref,row)
        original=row['artifacts']['evaluation-archive.json'];actual=value['artifacts']['evaluation-archive.json']
        for key in ('encoding','raw_bytes','raw_sha256','stored_bytes','stored_sha256'):
            self.assertEqual(actual[key],original[key])
        self.assertIn('/AxoneMainEvaluation/'+row['case_id']+'/',actual['data_relative_path'])

    def test_20_actual_closed355_all_ten_cases_are_required(self):
        path=Path(os.environ['AXONE_POSTCAL_STATE_PROTOCOL'])
        policy=json.loads(path.read_bytes());ref=policy['audit_reference']
        documents={}
        for key in ('owner','proof'):
            r=ref[key];raw=Path(r['path']).read_bytes()
            self.assertEqual(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
                             {k:r[k] for k in ('bytes','sha256')})
            documents[key]=json.loads(raw)
        rows=p.audit(documents['owner'],documents['proof'],ref)
        self.assertEqual(len(rows),10)
        self.assertEqual([r['case_id'] for r in rows],list(p.CASES))


if __name__=='__main__':
    unittest.main()
