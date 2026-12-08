"""Private join fixtures; never publish them as real P6/P7 evidence."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bound_p7_authoring as authoring
import accounted_parent_publication as publication
import bind_robustness_batches as bindings
import robustness_runtime_projection as runtime
import test_accounted_parent_catalog as catalogue_fixture
from test_accounted_parent_publication import fixture as publication_fixture
from test_retained_p7_parent import declaration as composite_fixture


def publication_documents():
    values = publication_fixture()
    reference, reference_record, owner, owner_record, proof, proof_record, settlement = values
    owner['capacity_settlement'] = settlement
    proof['archive_pointer'] = dict(path=str(authoring.D/reference['pointer']['archive_relative']))
    marker = publication.publication(*values)
    marker.update(owner_path=str(authoring.OWNER), worker_verification_path=str(authoring.PROOF),
                  reference_path=str(authoring.REFERENCE), archive_pointer_path=proof['archive_pointer']['path'])
    ref = dict(path=str(authoring.PUBLICATION), bytes=100, sha256='d'*64)
    documents = {str(authoring.PUBLICATION): marker, str(authoring.OWNER): owner,
                 str(authoring.PROOF): proof, str(authoring.REFERENCE): reference,
                 proof['archive_pointer']['path']: dict(private_pointer_fixture=True)}
    return ref, documents


class BoundP7Authoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalogue_fixture.AccountedCatalogue.setUpClass()
        cls.catalogue = copy.deepcopy(catalogue_fixture.AccountedCatalogue.fixture)
        cls.catalogue['reader_producer_root'] = 'a'*40
        cls.catalogue['reader_canonical_lf_sha256'] = 'b'*64
        cls.publication_record, documents = publication_documents()
        cls.reference = documents[str(authoring.REFERENCE)]
        cls.request = authoring.request_from_catalogue(cls.catalogue, cls.reference, cls.publication_record)
        cls.actual = []
        for row in cls.catalogue['parents']:
            if row['evidence_kind'] != 'retained_composite':
                cls.actual.append(copy.deepcopy(row['parent_binding']))
                continue
            value = composite_fixture()
            value['model_id'] = row['model_id']
            refs = copy.deepcopy(row['retained_outcome']['references'])
            value['evaluation_native_pointer'] = refs['tail_native_pointer']
            value['evaluation_analysis_pointer'] = refs['tail_analysis_pointer']
            value['retained_parent_evidence'].update(pointers=refs, completed_main_catalog=copy.deepcopy(cls.reference))
            cls.actual.append(value)
        cls.gate = dict(catalogue=cls.catalogue, reference=cls.reference, request=cls.request, records=[])

    def test_01_all310_typed_requests_preserve_all_four_evidence_classes(self):
        before = copy.deepcopy(self.catalogue)
        request = authoring.request_from_catalogue(self.catalogue, self.reference, self.publication_record)
        self.assertEqual(len(request['parents']), 310)
        self.assertEqual({row['model_id'] for row in request['parents']}, set(bindings.expected_parents()))
        self.assertEqual(sum(row.get('evidence_kind') == 'retained_main_composite' for row in request['parents']), 10)
        self.assertEqual(sum(row.get('evidence_kind') == 'retained_postcal_partial' for row in request['parents']), 10)
        self.assertEqual(self.catalogue, before)
        request['accounted_parent_catalog']['pointer']['sha256'] = 'e'*64
        self.assertEqual(self.reference['pointer']['sha256'], 'b'*64)

    def test_02_missing_duplicate_and_promoted_catalogues_are_refused(self):
        for mode in ('missing', 'duplicate', 'promoted'):
            value = copy.deepcopy(self.catalogue)
            if mode == 'missing': value['parents'].pop()
            elif mode == 'duplicate': value['parents'][-1] = value['parents'][0]
            else: value['p6_full_numeric_completion'] = True
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                authoring.request_from_catalogue(value, self.reference, self.publication_record)

    def test_03_unrelated_producer_or_publication_path_is_refused(self):
        for reference, physical in ((dict(self.reference, reader_producer_root='e'*40), self.publication_record),
                                    (self.reference, dict(self.publication_record, path='E:/private/other.json'))):
            with self.subTest(physical=physical), self.assertRaises(ValueError):
                authoring.request_from_catalogue(self.catalogue, reference, physical)

    def test_04_partial_states_retain_gaps_and_unknown_runtime(self):
        selected = [row for row in self.request['parents'] if row.get('evidence_kind') == 'retained_postcal_partial']
        expected = [row for row in self.catalogue['parents'] if row['evidence_kind'] == 'retained_postcal_partial']
        self.assertEqual([row['retained_postcal_state'] for row in selected],
                         [row['parent_binding']['retained_postcal_parent_evidence']['state'] for row in expected])
        self.assertEqual([row['original_runtime_status'] for row in expected], ['captured_failed']*9+['unknown'])
        self.assertTrue(all(row['independent_counts'] is None for row in expected))

    def test_05_exact_final_publication_is_reconstructed_from_closed_documents(self):
        ref, documents = publication_documents()
        with patch.object(authoring, 'read_reference', side_effect=lambda row: copy.deepcopy(documents[row['path']])):
            checked = authoring.publication_documents(ref)
        self.assertEqual(checked['reference'], self.reference)
        self.assertEqual(len(checked['records']), 5)

    def test_06_unclosed_failed_and_forced_publisher_cannot_author(self):
        for change in (dict(all_processes_closed=False), dict(returncode=1), dict(descendants_terminated=True)):
            ref, documents = publication_documents()
            documents[str(authoring.OWNER)]['owned_job'].update(change)
            with patch.object(authoring, 'read_reference', side_effect=lambda row: copy.deepcopy(documents[row['path']])):
                with self.subTest(change=change), self.assertRaises(ValueError): authoring.publication_documents(ref)

    def test_07_changed_marker_paths_settlement_or_counts_are_refused(self):
        for key, value in (('owner_path', 'E:/wrong.json'), ('capacity_settlement', {}), ('all310_parent_models_accounted', False)):
            ref, documents = publication_documents()
            documents[str(authoring.PUBLICATION)][key] = value
            with patch.object(authoring, 'read_reference', side_effect=lambda row: copy.deepcopy(documents[row['path']])):
                with self.subTest(key=key), self.assertRaises(ValueError): authoring.publication_documents(ref)

    def test_08_physical_metadata_digest_and_size_are_checked_before_parse(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'metadata.json'; path.write_bytes(b'{"fixture":true}')
            ref = dict(path=str(path), **authoring.record(path))
            self.assertEqual(authoring.read_reference(ref), dict(fixture=True))
            path.write_bytes(b'{"fixture":null}')
            with self.assertRaisesRegex(ValueError, 'physical_bytes'): authoring.read_reference(ref)
            with self.assertRaisesRegex(ValueError, 'bounded_regular_file'): authoring.read_reference(dict(ref, bytes=2**20+1))

    def test_09_catalogue_reference_requires_closed_publication_before_selected_access(self):
        for key in ('accounted_parent_catalog', 'accounted_publication_record'):
            request = copy.deepcopy(self.request); request.pop(key)
            with patch.object(bindings, 'resolve_parent') as selected:
                with self.assertRaisesRegex(ValueError, 'required_together'):
                    authoring.bind_request(None, request, {}, None, None, None)
                selected.assert_not_called()

    def test_10_failed_global_handoff_prevents_every_selected_reader(self):
        with patch.object(authoring, 'open_catalogue', side_effect=ValueError('actual global handoff failed')), \
             patch.object(bindings, 'resolve_parent') as selected:
            with self.assertRaisesRegex(ValueError, 'actual global handoff failed'):
                authoring.bind_request(None, self.request, {}, None, None, None)
            selected.assert_not_called()

    def test_11_request_omissions_reordering_and_state_edits_are_refused(self):
        for mode in ('missing', 'order', 'partial', 'scope'):
            request = copy.deepcopy(self.request)
            if mode == 'missing': request['parents'].pop()
            elif mode == 'order': request['parents'].reverse()
            elif mode == 'scope': request['scope'] = bindings.ENGINEERING
            else:
                row = next(row for row in request['parents'] if row.get('evidence_kind') == 'retained_postcal_partial')
                row['retained_postcal_state']['original_missing_windows'] = 0
            with patch.object(authoring, 'open_catalogue', return_value=self.gate), patch.object(bindings, 'resolve_parent') as selected:
                with self.subTest(mode=mode), self.assertRaises(ValueError):
                    authoring.bind_request(None, request, {}, None, None, None)
                selected.assert_not_called()

    def test_12_full_resource_projection_keeps_all16740_references_and1674_groups(self):
        source = Path(os.environ['AXONE_READER_SOURCE_ROOT'])
        inputs = bindings.source_inputs(source)
        by_id = {row['model_id']: row for row in self.actual}
        with patch.object(authoring, 'open_catalogue', return_value=self.gate), \
             patch.object(bindings, 'resolve_parent', side_effect=lambda data, item, *args: copy.deepcopy(by_id[item['model_id']])) as selected:
            actual, bound, gate = authoring.bind_request(None, self.request, inputs, None, None, None)
        self.assertEqual(selected.call_count, 310)
        self.assertEqual(len(bound), 17118)
        import robustness_native_contract as native
        code = Path(os.environ['AXONE_AUTHORING_CODE_ROOT'])
        def source_bytes(name):
            path = code/Path(name).name
            return path.read_bytes() if path.is_file() and (name.startswith(bindings.h.SCRIPTS) or name.startswith('Tests/')) else (source/name).read_bytes()
        shared = [native.canonical_record(name, source_bytes(name)) for name in native.OWN]
        policy = dict(registry_directory=r'C:\Projects\nmsdk-axone-control\unit-P7-capacity',
                      capability_record=dict(bytes=3, sha256='0'*64))
        external = [dict(name='archive_marker', path=bindings.DATA+r'\archive.root.json', bytes=3, sha256='1'*64),
                    dict(name='P7_capacity_policy', path=policy['registry_directory']+r'\capability.json', bytes=3, sha256='0'*64)]
        files = runtime.projection_files(bound, source_bytes, shared,
                                         '0'*40, '1'*40, policy, external)
        index, shards, unused = native.selectors(files.__getitem__)
        self.assertEqual((index['model_count'], index['task_count'], len(shards)), (310, 16740, 66))
        self.assertEqual(index['accounted_parent_catalog'], self.reference)
        for shard in shards:
            for task in shard['tasks']:
                self.assertEqual(json.loads(files[task['record']['workspace_path']])['accounted_parent_catalog'], self.reference)
        group_plan = json.loads(files[bindings.BASE+'window-group-plan-v1/index.json'])
        self.assertEqual(len(group_plan['groups']), 1674)
        control = json.loads(files[bindings.BASE+'window-control-v1/plan.json'])
        self.assertEqual((control['source_model_count'], control['source_task_count']), (310, 16740))
        self.assertEqual(len(control['case_ids']), 11)
        self.assertIs(gate['reference']['p6_full_numeric_completion'], False)

    def test_13_changed_last_direct_binding_is_refused_before_any_output(self):
        actual = copy.deepcopy(self.actual)
        row = next(row for row in reversed(actual) if row['schema_version'] == 1)
        row['evaluation_native_pointer']['sha256'] = 'e'*64
        with self.assertRaisesRegex(ValueError, 'same_full_direct_or_partial_binding'): authoring.same_bindings(self.gate, actual)

    def test_14_partial_cannot_be_promoted_or_omitted_after_full_reader(self):
        for mode in ('promote', 'missing', 'duplicate'):
            actual = copy.deepcopy(self.actual)
            partial = next(row for row in actual if row.get('evidence_kind') == 'retained_postcal_partial')
            if mode == 'promote': partial['classifier_accepted_before_test'] = True
            elif mode == 'missing': actual.remove(partial)
            else: actual[-1] = actual[0]
            with self.subTest(mode=mode), self.assertRaises(ValueError): authoring.same_bindings(self.gate, actual)

    def test_15_changed_composite_pointer_is_refused(self):
        actual = copy.deepcopy(self.actual)
        row = next(row for row in actual if row.get('evidence_kind') == 'retained_main_composite')
        row['retained_parent_evidence']['pointers']['original_native_pointer']['sha256'] = 'e'*64
        with self.assertRaises(ValueError): authoring.same_bindings(self.gate, actual)

    def test_16_closed_evidence_mutation_is_caught_before_write(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'finalizer.json'; path.write_bytes(b'{"closed":true}')
            gate = dict(records=[dict(path=str(path), **authoring.record(path))])
            authoring.unchanged(gate)
            path.write_bytes(b'{"closed":null}')
            with self.assertRaisesRegex(ValueError, 'closed_evidence_changed_before_write'): authoring.unchanged(gate)
        authoring.unchanged(None)

    def test_17_legacy_scope_keeps_existing_resolution_without_implicit_catalogue(self):
        request = dict(kind=authoring.REQUEST_KIND, schema_version=1, scope=bindings.ENGINEERING,
                       parents=[dict(model_id='unit-parent')])
        with patch.object(authoring, 'open_catalogue') as opened, \
             patch.object(bindings, 'resolve_parent', return_value='unit-binding') as selected, \
             patch.object(bindings, 'declaration_files', return_value={'unit': b'fixture'}) as declared:
            actual, files, gate = authoring.bind_request('data', request, 'inputs', 'seal', 'codec', 'reader')
        opened.assert_not_called(); selected.assert_called_once()
        declared.assert_called_once_with(['unit-binding'], 'inputs', bindings.ENGINEERING, None)
        self.assertIsNone(gate)

    def test_18_open_catalogue_calls_real_handoff_before_consuming_its_catalogue(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'result.json'
            path.write_bytes(bindings.encode(self.catalogue))
            handed = dict(global_parent_catalog_admitted=True, selected_parent_still_requires_full_archive_verification=True,
                          p6_full_numeric_completion=False, control_records={}, finalizer_records=[])
            with patch.object(authoring, 'publication_documents', return_value=dict(reference=self.reference, records=[])), \
                 patch.object(authoring.catalogue, 'handoff', return_value=handed) as handoff, \
                 patch.object(authoring.catalogue, 'archive_pointer', return_value=dict(attempt_relative='unit')) as pointer, \
                 patch.object(authoring.catalogue.legacy, 'member', return_value=Path(temporary)), \
                 patch('retained_p7_parent.input_adapter', return_value='input-adapter'):
                gate = authoring.open_catalogue(self.publication_record, 'data', 'seal')
            handoff.assert_called_once_with('data', self.reference, 'seal', 'input-adapter')
            pointer.assert_called_once_with('data', self.reference['pointer'], 'seal', 'analysis', full=False)
            self.assertEqual(gate['request'], self.request)
            self.assertEqual(gate['records'], [dict(path=str(path), **authoring.record(path))])


if __name__ == '__main__':
    unittest.main()
