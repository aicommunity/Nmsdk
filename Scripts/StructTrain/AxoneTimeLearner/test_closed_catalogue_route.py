"""Addressed metadata-route tests against immutable432, with private mutations.

The saved real publication is required. Mutations only exist in memory and
are never written as scientific observations or published parent evidence.
"""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

import bound_p7_authoring as authoring


class ClosedCatalogueRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = copy.deepcopy(authoring.CLOSED432_RECORD)
        marker = authoring.read_reference(cls.ref)
        cls.paths = authoring.publication_paths(cls.ref)
        cls.documents = {cls.ref['path']: marker}
        for key, record_key in (('owner', 'owner_record'), ('proof', 'worker_verification'), ('reference', 'reference_record')):
            path = str(cls.paths[key]); ref = dict(path=path, **marker[record_key])
            cls.documents[path] = authoring.read_reference(ref)
        reference = cls.documents[str(cls.paths['reference'])]
        pointer = dict(path=marker['archive_pointer_path'],
            **{k: reference['pointer'][k] for k in ('bytes', 'sha256')})
        cls.documents[pointer['path']] = authoring.read_reference(pointer)

    def mutated(self):
        documents = copy.deepcopy(self.documents)
        return (documents, documents[self.ref['path']], documents[str(self.paths['owner'])],
                documents[str(self.paths['proof'])], documents[str(self.paths['reference'])])

    def read_private(self, documents, ref=None):
        with patch.object(authoring, 'read_reference', side_effect=lambda r: copy.deepcopy(documents[r['path']])):
            return authoring.publication_documents(self.ref if ref is None else ref)

    def test_real_closed432_publication_and_all_five_records(self):
        result = authoring.publication_documents(self.ref)
        self.assertEqual(len(result['records']), 5)
        self.assertEqual(result['reference']['parent_count'], 310)
        self.assertEqual(result['reference']['partial_numeric_parent_count'], 10)
        self.assertIs(result['reference']['p6_full_numeric_completion'], False)

    def test_changed_immutable_publication_digest_fails_before_read(self):
        with patch.object(authoring, 'read_reference') as reader:
            with self.assertRaisesRegex(ValueError, 'exact_closed432'):
                authoring.publication_documents(dict(self.ref, sha256='0'*64))
            reader.assert_not_called()

    def test_unregistered_publisher_path_is_refused_before_read(self):
        with patch.object(authoring, 'read_reference') as reader:
            with self.assertRaises(ValueError):
                authoring.publication_documents(dict(self.ref, path=str(authoring.CLOSED432.parent/'other.json')))
            reader.assert_not_called()

    def test_foreign_owner_path_is_refused(self):
        documents, marker, *_ = self.mutated(); marker['owner_path'] = str(authoring.OWNER)
        with self.assertRaises(ValueError): self.read_private(documents)

    def test_failed_unclosed_or_forced_worker_is_refused(self):
        for change in (dict(returncode=1), dict(all_processes_closed=False), dict(descendants_terminated=True)):
            documents, _, owner, _, _ = self.mutated(); owner['owned_job'].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError): self.read_private(documents)

    def test_consistently_substituted_producer_is_refused(self):
        documents, marker, owner, proof, reference = self.mutated()
        owner['producer_root'] = proof['producer_root'] = reference['reader_producer_root'] = '0'*40
        marker['reference'] = copy.deepcopy(reference)
        with self.assertRaisesRegex(ValueError, 'closed432_producer'): self.read_private(documents)

    def test_both_independent_handoffs_are_required(self):
        documents, _, _, proof, _ = self.mutated(); proof['original_and_derived_full_handoffs_complete'] = False
        with self.assertRaisesRegex(ValueError, 'closed432_independent'): self.read_private(documents)

    def test_collector_replay_is_not_an_admitted_scope(self):
        documents, _, _, proof, _ = self.mutated(); proof['collector_repeated'] = True
        with self.assertRaisesRegex(ValueError, 'closed432_independent'): self.read_private(documents)

    def test_partial_parent_count_cannot_be_promoted(self):
        documents, _, _, proof, _ = self.mutated(); proof['partial_numeric_parent_count'] = 0
        with self.assertRaises(ValueError): self.read_private(documents)

    def test_predecessor_negatives_must_be_preserved(self):
        for key in ('original375_negative_preserved', 'original431_negative_preserved'):
            documents, _, _, proof, _ = self.mutated(); proof[key] = False
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'closed432_independent'):
                self.read_private(documents)

    def legacy_private(self):
        documents, marker, owner, proof, reference = self.mutated()
        ref = dict(path=str(authoring.PUBLICATION), bytes=100, sha256='d'*64)
        for key in ('original375_negative_preserved', 'original431_negative_preserved',
                    'original_and_derived_full_handoffs_complete', 'collector_repeated'):
            proof.pop(key)
        marker.update(owner_path=str(authoring.OWNER), worker_verification_path=str(authoring.PROOF),
            reference_path=str(authoring.REFERENCE))
        return ref, {ref['path']: marker, str(authoring.OWNER): owner, str(authoring.PROOF): proof,
            str(authoring.REFERENCE): reference, marker['archive_pointer_path']: documents[marker['archive_pointer_path']]}

    def test_original375_route_keeps_its_previous_scope(self):
        ref, documents = self.legacy_private()
        self.assertFalse(authoring.publication_paths(ref)['successor'])
        self.assertEqual(self.read_private(documents, ref)['reference']['parent_count'], 310)

    def test_original375_route_still_rejects_failed_worker(self):
        ref, documents = self.legacy_private(); documents[str(authoring.OWNER)]['owned_job']['returncode'] = 1
        with self.assertRaises(ValueError): self.read_private(documents, ref)

    def test_numeric_completion_is_not_granted_by_metadata_acceptance(self):
        documents, _, _, proof, _ = self.mutated(); proof['p6_full_numeric_completion'] = True
        with self.assertRaises(ValueError): self.read_private(documents)


if __name__ == '__main__':
    unittest.main()
