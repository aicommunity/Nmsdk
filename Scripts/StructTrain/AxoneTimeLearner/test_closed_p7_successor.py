"""Addressed successor metadata tests; private markers never claim real closure."""
import copy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import accounted_compute_handoff as handoff
import bound_p7_authoring as authoring
import closed_p7_projection as projection


def private_reference(path):
    return dict(path=str(path), bytes=3, sha256='1'*64)


def private_authoring():
    """In-memory protocol candidate, deliberately not a scientific archive."""
    ref = private_reference(projection.CLOSED434)
    paths = projection.authoring_paths(ref)
    marker = dict(kind='axone_closed_full_P7_authoring_publication', complete=True,
        owner=private_reference(paths['owner']), verification=private_reference(paths['proof']),
        models_executed=False, compiler_executed=False, scientific_P7_admitted=False)
    job = dict(execution='completed', validity='valid', returncode=0,
        all_processes_closed=True, descendants_terminated=False,
        process_times=dict(creation_filetime='134412908101491643'),
        job_name='Local\\AxoneWorker-103b89a4-d6ee-4f10-a6e5-98f65fa92902')
    owner = dict(finished=True, complete=True, models_executed=False, scientific_P7_admitted=False,
        verification=marker['verification'], owned_job=job)
    proof = dict(finished=True, complete=True, compiled_sdk_unchanged=True, compiler_executed=False,
        models_executed=False, training_performed=False, scientific_P7_admitted=False,
        producer_root='746171d0de46eba27c8c367fe99273c4753fc139',
        bin_commit='0132b37421544ea1f650c7c05c2cb4e25d73e745', source_snapshot=str(paths['snapshot']),
        projection_directory=str(paths['projection']), configuration_files=35601, parent_count=310,
        scientific_cases=16740, group_count=1674, complete_numeric_parents=300, partial_numeric_parents=10,
        p6_full_numeric_completion=False, control_aliases=11,
        projection_inventory=private_reference(paths['inventory']),
        actual_publication=copy.deepcopy(authoring.CLOSED432_RECORD),
        capacity_policy=dict(registry_directory=str(paths['registry'])),
        qualified_materializer_reused=True, qualified_dependency_delta_rechecked=True,
        original407_repeated=False, original410_repeated=False, old_source_suites_repeated=False)
    documents = {ref['path']: marker, str(paths['owner']): owner, str(paths['proof']): proof}
    return ref, documents, owner, proof


class ClosedP7SuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        documents = authoring.publication_documents(authoring.CLOSED432_RECORD)
        cls.catalogue = documents['reference']
        cls.previous = json.loads(Path(os.environ['AXONE_SUCCESSOR_PREDECESSOR']).read_bytes())
        cls.specification = handoff.declaration(cls.previous, cls.catalogue, authoring.CLOSED432_RECORD)

    def candidate(self, edit=None):
        ref, documents, owner, proof = private_authoring()
        if edit is not None:
            edit(ref, documents, owner, proof)
        return projection.closed_authoring(ref, lambda record: copy.deepcopy(documents[record['path']]))

    def test_01_actual432_reference_constructs_schema5_without_promotion(self):
        value = self.specification
        self.assertEqual(value['schema_version'], 5)
        self.assertEqual(value['accounted_publication_record'], authoring.CLOSED432_RECORD)
        self.assertEqual(value['accounted_parent_catalog']['parent_count'], 310)
        self.assertEqual(value['accounted_parent_catalog']['partial_numeric_parent_count'], 10)
        self.assertIs(value['accounted_parent_catalog']['p6_full_numeric_completion'], False)
        self.assertEqual(value['P6'], self.previous['P6'])

    def test_02_foreign_catalogue_producer_is_refused(self):
        value = copy.deepcopy(self.specification)
        value['accounted_parent_catalog']['reader_producer_root'] = '0'*40
        with self.assertRaisesRegex(ValueError, 'closed432_catalogue_producer'):
            handoff.contract(value)

    def test_03_changed432_immutable_publication_is_refused(self):
        for edit in (dict(bytes=2228), dict(sha256='0'*64)):
            value = copy.deepcopy(self.specification); value['accounted_publication_record'].update(edit)
            with self.subTest(edit=edit), self.assertRaises(ValueError): handoff.contract(value)

    def test_04_unknown_catalogue_route_is_refused(self):
        value = copy.deepcopy(self.specification)
        value['accounted_publication_record']['path'] = str(authoring.CLOSED432.parent/'other.json')
        with self.assertRaises(ValueError): handoff.contract(value)

    def test_05_legacy_metadata_contract_remains_separate(self):
        value = handoff.declaration(self.previous, self.catalogue, private_reference(authoring.PUBLICATION))
        self.assertEqual(value['accounted_publication_record']['path'], str(authoring.PUBLICATION))
        self.assertIsNone(handoff.contract(value))

    def test_06_partial_numeric_outcomes_cannot_be_promoted(self):
        value = copy.deepcopy(self.specification)
        value['accounted_parent_catalog']['p6_full_numeric_completion'] = True
        with self.assertRaises(ValueError): handoff.contract(value)

    def test_07_existing_compute_dispatch_accepts_new_explicit_contract(self):
        import robustness_compute_guard as compute
        self.assertIsNone(compute.contract(self.specification))

    def test_08_failed_publisher_stops_before_catalogue_handoff(self):
        with patch.object(authoring, 'publication_documents', side_effect=ValueError('not closed')), \
             patch.object(handoff.catalogue, 'handoff') as full:
            with self.assertRaisesRegex(ValueError, 'not closed'):
                handoff.readback(Path('E:/private'), self.specification, None)
            full.assert_not_called()

    def test_09_private434_candidate_uses_canonical_roles_without_old_positive_aliases(self):
        gate = self.candidate()
        self.assertEqual(projection.catalogue_publication(gate), authoring.CLOSED432_RECORD)
        self.assertNotIn('original375_publication', gate)
        self.assertNotIn('original407_may_not_be_repeated', gate)
        self.assertIs(gate['scientific_P7_admitted'], False)

    def test_10_unknown_authoring_route_stops_before_document_read(self):
        for path in (projection.D/'Reviews/bound-p7-author434-01/publication.json',
                     projection.D/'Reviews/other/publication.json'):
            with patch('builtins.open') as reader:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    projection.closed_authoring(private_reference(path), reader)
                reader.assert_not_called()

    def test_11_failed_live_unclosed_or_forced_worker_is_refused(self):
        for change in (dict(execution='running'), dict(returncode=1), dict(returncode=False),
                       dict(all_processes_closed=False), dict(descendants_terminated=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.candidate(lambda r, d, o, p: o['owned_job'].update(change))

    def test_12_owner_verification_link_cannot_be_substituted(self):
        with self.assertRaises(ValueError):
            self.candidate(lambda r, d, o, p: o.update(verification=private_reference(projection.PROOF)))

    def test_13_wrong_worker_filetime_is_refused(self):
        with self.assertRaises(ValueError):
            self.candidate(lambda r, d, o, p: o['owned_job']['process_times'].update(creation_filetime='1'))

    def test_14_wrong_owned_job_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'actual434_owned_job'):
            self.candidate(lambda r, d, o, p: o['owned_job'].update(job_name='Local\\other'))

    def test_15_other_producer_or_bin_is_refused(self):
        for key in ('producer_root', 'bin_commit'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.candidate(lambda r, d, o, p: p.update({key: '0'*40}))

    def test_16_other_projection_snapshot_or_registry_is_refused(self):
        for key in ('projection_directory', 'source_snapshot', 'capacity_policy'):
            value = dict(registry_directory='C:/private') if key == 'capacity_policy' else 'C:/private'
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.candidate(lambda r, d, o, p: p.update({key: value}))

    def test_17_missing_qualification_or_repeated_old_task_is_refused(self):
        for key, value in (('qualified_materializer_reused', False), ('qualified_dependency_delta_rechecked', False),
                           ('original407_repeated', True), ('original410_repeated', True),
                           ('old_source_suites_repeated', True)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.candidate(lambda r, d, o, p: p.update({key: value}))

    def test_18_changed_scope_or_partial_promotion_is_refused(self):
        for key, value in (('configuration_files', 54), ('scientific_cases', 16739), ('parent_count', 309),
                           ('partial_numeric_parents', 0), ('complete_numeric_parents', 310),
                           ('p6_full_numeric_completion', True), ('control_aliases', True)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.candidate(lambda r, d, o, p: p.update({key: value}))

    def test_19_foreign_or_changed_catalogue_publication_is_refused(self):
        for edit in (dict(path=str(projection.PUBLISHER)), dict(sha256='0'*64)):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                self.candidate(lambda r, d, o, p: p['actual_publication'].update(edit))

    def test_20_legacy_role_cannot_be_injected_into_successor_gate(self):
        gate = self.candidate(); gate['original375_publication'] = private_reference(projection.PUBLISHER)
        with self.assertRaises(ValueError): projection.catalogue_publication(gate)


if __name__ == '__main__':
    unittest.main()
