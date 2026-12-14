"""Private source-route mutations; no invented scientific result is persisted."""
import copy
import json
import unittest

import bound_p7_authoring as authoring
import closed_p7_projection as source
import full_bound_p7_build as full
import full_bound_p7_artifacts as artifacts
from test_closed_p7_successor import private_authoring
from test_full_bound_p7_build import FullBoundP7Build, closed_fixture, content, oid, raw, ref


def private_derivative():
    original_ref, originals, unused_owner, unused_proof = private_authoring()
    owner_path = full.C/'closed-p7-derivative436-owner-01/result.json'
    proof_path = full.CLOSED436.parent/'verification.json'
    marker = dict(kind='axone_closed_full_P7_compute_derivative_publication', complete=True,
        owner=ref(owner_path), verification=ref(proof_path), models_executed=False,
        compiler_executed=False, scientific_P7_admitted=False)
    owner = dict(complete=True, finished=True, models_executed=False, scientific_P7_admitted=False,
        verification=ref(proof_path), owned_job=dict(execution='completed', validity='valid', returncode=0,
            all_processes_closed=True, descendants_terminated=False,
            process_times=dict(creation_filetime='134412926792698956'),
            job_name='Local\\AxoneWorker-c66d90bd-1d75-46ee-9adf-a80182314630'))
    proof = dict(complete=True, finished=True, source_authoring_projection_unchanged=True,
        full35601_source_files_read_back=True, compiled_sdk_unchanged=True, source_only_derivative=True,
        publication_to_Git_still_required=True, compiler_executed=False, models_executed=False,
        training_performed=False, scientific_P7_admitted=False, original407_repeated=False,
        original410_repeated=False, source_author434_repeated=False, old_source_suites_repeated=False,
        p6_full_numeric_completion=False, actual_full_bound_build_executed=False,
        producer_root='9cb0fc315649d295749527b02a0fea37eae947c7',
        bin_commit='76e97be1107299cfbdca18c110b51635c4066bb1', scientific_files_unchanged=33858,
        scientific_conditions_unchanged=16740, parent_bindings_unchanged=310, partial_numeric_parents=10,
        control_aliases=11, source_authoring_publication=original_ref, source_authoring_route=source.CLOSED434_ROUTE,
        catalogue_publication=copy.deepcopy(authoring.CLOSED432_RECORD),
        output=dict(projection_directory='C:/Projects/axp7-compute436-01', configuration_files=35602,
            inventory=ref(full.CLOSED436.parent/'derivative-files.json'), predecessor_record={}))
    documents = {str(full.CLOSED436): marker, str(owner_path): owner, str(proof_path): proof}
    def admit_original(record):
        return source.closed_authoring(record, lambda row: copy.deepcopy(originals[row['path']]))
    return documents, owner, proof, admit_original


class ClosedP7BuildSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse only a tiny metadata-fixture constructor; no previous test runs.
        FullBoundP7Build.setUpClass()
        cls.files = dict(FullBoundP7Build.files)
        value = json.loads(cls.files[full.PRED]); value['accounted_publication_record'] = authoring.CLOSED432_RECORD
        cls.files[full.PRED] = raw(value)
        cls.refs = {name: content(value) for name, value in cls.files.items()}
        cls.predecessor = dict(workspace_path=full.PRED, **cls.refs[full.PRED])
        docs, unused_owner, unused_proof, original = private_derivative()
        cls.gate = full.closed_derivative(ref(full.CLOSED436), lambda row: docs[row['path']], original)
        cls.gate['predecessor_record'] = cls.predecessor
        cls.inventory = dict(kind='axone_full_P7_compute_derivative_projection', schema_version=2,
            configuration_files=35602, source_authoring_publication=cls.gate['source_authoring_publication'],
            source_authoring_route=source.CLOSED434_ROUTE, catalogue_publication=authoring.CLOSED432_RECORD,
            scientific_P7_admitted=False, models_executed=False, compiler_executed=False,
            files=cls.refs, source_bytes=sum(r['bytes'] for r in cls.refs.values()),
            derivative_summary=dict(FullBoundP7Build.summary, source_predecessor_record=cls.predecessor))

    def candidate(self, edit=None, original=None):
        docs, owner, proof, callback = private_derivative()
        if edit is not None: edit(docs, owner, proof)
        return full.closed_derivative(ref(full.CLOSED436), lambda row: docs[row['path']], callback if original is None else original)

    def admit(self, files=None, inventory=None, gate=None, published=None):
        files = self.files if files is None else files
        return full.admitted_data(self.gate if gate is None else gate, self.inventory if inventory is None else inventory,
            files.__getitem__, (lambda name: oid(files[name])) if published is None else published)

    def roles(self):
        return dict(derivative_route=full.CLOSED436_ROUTE, source_authoring_route=source.CLOSED434_ROUTE,
            actual_closed_derivative_source_readback=True, actual_closed_catalogue_handoff_readback=True,
            source_derivative_publication=ref(full.CLOSED436),
            source_authoring_publication=self.gate['source_authoring_publication'], catalogue_publication=authoring.CLOSED432_RECORD)

    def test_01_private_chain_has_only_actual_canonical_roles(self):
        gate = self.candidate()
        self.assertEqual(gate['catalogue_publication'], authoring.CLOSED432_RECORD)
        self.assertNotIn('original407_publication', gate); self.assertNotIn('original375_publication', gate)
        self.assertIs(gate['scientific_P7_admitted'], False)

    def test_02_unknown_derivative_is_refused_before_any_document(self):
        def unexpected(*args): raise AssertionError('no document should be read')
        with self.assertRaises(ValueError): full.closed_derivative(ref(full.D/'Reviews/other/publication.json'), unexpected, unexpected)

    def test_03_failed_live_unclosed_or_forced_worker_is_refused(self):
        for edit in (dict(execution='running'), dict(returncode=1), dict(returncode=False),
                     dict(all_processes_closed=False), dict(descendants_terminated=True)):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                self.candidate(lambda d, o, p: o['owned_job'].update(edit))

    def test_04_wrong_worker_or_job_is_refused(self):
        for mode in ('worker', 'job'):
            def edit(d, o, p):
                if mode == 'worker': o['owned_job']['process_times']['creation_filetime'] = '1'
                else: o['owned_job']['job_name'] = 'Local\\other'
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.candidate(edit)

    def test_05_other_producer_or_bin_is_refused(self):
        for key in ('producer_root', 'bin_commit'):
            with self.subTest(key=key), self.assertRaises(ValueError): self.candidate(lambda d, o, p: p.update({key: '0'*40}))

    def test_06_partial_or_scientific_scope_cannot_be_promoted_or_reduced(self):
        for key, value in (('partial_numeric_parents', 0), ('scientific_conditions_unchanged', 54),
                           ('parent_bindings_unchanged', True), ('p6_full_numeric_completion', True)):
            with self.subTest(key=key), self.assertRaises(ValueError): self.candidate(lambda d, o, p: p.update({key: value}))

    def test_07_original_source_reader_failure_is_not_swallowed(self):
        def reject(*args): raise ValueError('actual434 not closed')
        with self.assertRaisesRegex(ValueError, 'actual434 not closed'): self.candidate(original=reject)

    def test_08_wrong_catalogue_or_source_reference_is_refused(self):
        for mode in ('catalogue', 'source'):
            def edit(d, o, p):
                if mode == 'catalogue': p['catalogue_publication'] = ref(source.PUBLISHER)
                else: p['source_authoring_publication'] = ref(source.PUBLICATION)
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.candidate(edit)

    def test_09_missing_readback_or_old_replay_is_refused(self):
        for key, value in (('full35601_source_files_read_back', False), ('source_only_derivative', False),
                           ('source_author434_repeated', True), ('original410_repeated', True)):
            with self.subTest(key=key), self.assertRaises(ValueError): self.candidate(lambda d, o, p: p.update({key: value}))

    def test_10_foreign_projection_or_inventory_is_refused(self):
        for mode in ('projection', 'inventory'):
            def edit(d, o, p):
                if mode == 'projection': p['output']['projection_directory'] = 'C:/private'
                else: p['output']['inventory'] = ref(full.PROOF)
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.candidate(edit)

    def test_11_legacy_private_contract_remains_separate(self):
        docs, prior = closed_fixture()
        gate = full.closed_derivative(ref(full.PUBLICATION), lambda row: docs[row['path']], lambda row: prior)
        self.assertIn('original407_publication', gate); self.assertNotIn('derivative_route', gate)

    def test_12_every35602_member_is_read_and_compared_to_published_oid(self):
        names = []
        result = self.admit(published=lambda name: (names.append(name), oid(self.files[name]))[1])
        self.assertEqual(names, list(self.files)); self.assertEqual(result['configuration_files'], 35602)
        self.assertIs(result['p6_full_numeric_completion'], False)

    def test_13_last_physical_member_change_is_refused(self):
        files = dict(self.files); files[full.PRED] += b' '
        with self.assertRaisesRegex(ValueError, 'physical_source_changed'): self.admit(files=files)

    def test_14_last_unpublished_oid_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'not_exactly_published'):
            self.admit(published=lambda name: '0'*40 if name == full.PRED else oid(self.files[name]))

    def test_15_schema1_cannot_impersonate_successor_data(self):
        with self.assertRaises(ValueError): self.admit(inventory=dict(self.inventory, schema_version=1))

    def test_16_legacy_alias_cannot_be_injected_into_successor(self):
        gate = dict(self.gate, original375_publication=ref(source.PUBLISHER))
        with self.assertRaises(ValueError): self.admit(gate=gate)

    def test_17_predecessor_catalogue_binding_cannot_change(self):
        files = dict(self.files); value = json.loads(files[full.PRED]); value['accounted_publication_record'] = ref(source.PUBLISHER)
        files[full.PRED] = raw(value); refs = dict(self.refs); refs[full.PRED] = content(files[full.PRED])
        predecessor = dict(workspace_path=full.PRED, **refs[full.PRED])
        inventory = dict(self.inventory, files=refs, source_bytes=sum(r['bytes'] for r in refs.values()),
            derivative_summary=dict(self.inventory['derivative_summary'], source_predecessor_record=predecessor))
        with self.assertRaisesRegex(ValueError, 'accounted310_boundary'):
            self.admit(files=files, inventory=inventory, gate=dict(self.gate, predecessor_record=predecessor))

    def test_18_artifact_role_contract_accepts_canonical_chain_only(self):
        self.assertIsNone(artifacts.source_readback_roles(self.roles()))

    def test_19_artifact_missing_readback_or_legacy_positive_alias_is_refused(self):
        for key, value in (('actual_closed_derivative_source_readback', False), ('actual_closed_catalogue_handoff_readback', False),
                           ('actual_closed410_source_readback', True), ('actual_closed375_handoff_readback', True)):
            with self.subTest(key=key), self.assertRaises(ValueError): artifacts.source_readback_roles(dict(self.roles(), **{key: value}))

    def test_20_artifact_substituted_source_reference_is_refused(self):
        for key in ('source_derivative_publication', 'source_authoring_publication', 'catalogue_publication'):
            with self.subTest(key=key), self.assertRaises(ValueError): artifacts.source_readback_roles(dict(self.roles(), **{key: ref(source.PUBLISHER)}))

    def test_21_legacy_artifact_role_contract_remains_separate(self):
        self.assertIsNone(artifacts.source_readback_roles(dict(actual_closed410_source_readback=True, actual_closed375_handoff_readback=True)))

    def test_22_unknown_derivative_route_is_refused(self):
        with self.assertRaises(ValueError): self.admit(gate=dict(self.gate, derivative_route='other'))
        with self.assertRaises(ValueError): artifacts.source_readback_roles(dict(self.roles(), derivative_route='other'))


if __name__ == '__main__':
    unittest.main()
