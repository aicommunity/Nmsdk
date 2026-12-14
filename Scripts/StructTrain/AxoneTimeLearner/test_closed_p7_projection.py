"""Closed-source admission tests; fixtures are not model observations."""
import copy
import hashlib
import unittest

import closed_p7_projection as closed


def ref(path, size=1):
    return dict(path=str(path), bytes=size, sha256='a'*64)


def fixture():
    marker = dict(kind='axone_closed_full_P7_authoring_publication', complete=True,
        owner=ref(closed.OWNER), verification=ref(closed.PROOF), models_executed=False,
        compiler_executed=False, scientific_P7_admitted=False)
    job = dict(execution='completed', validity='valid', returncode=0,
        all_processes_closed=True, descendants_terminated=False,
        process_times=dict(creation_filetime=closed.WORKER_FT))
    owner = dict(complete=True, finished=True, models_executed=False, scientific_P7_admitted=False,
                 verification=ref(closed.PROOF), owned_job=job)
    proof = dict(complete=True, finished=True, compiled_sdk_unchanged=True, compiler_executed=False,
        models_executed=False, training_performed=False, scientific_P7_admitted=False,
        producer_root=closed.ROOT, bin_commit=closed.BIN, source_snapshot=str(closed.SNAPSHOT),
        projection_directory=str(closed.PROJECTION), configuration_files=35601, parent_count=310,
        scientific_cases=16740, group_count=1674, complete_numeric_parents=300, partial_numeric_parents=10,
        p6_full_numeric_completion=False, control_aliases=11, projection_inventory=ref(closed.INVENTORY),
        actual_publication=ref(closed.PUBLISHER),
        capacity_policy=dict(registry_directory=str(closed.C/'bound-p7-capacity407-01')))
    documents = {str(closed.PUBLICATION): marker, str(closed.OWNER): owner, str(closed.PROOF): proof}
    return documents, lambda row: documents[row['path']]


class ClosedP7Projection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Full cardinality with tiny metadata-only members; no scientific corpus.
        cls.raw = b'{}\n'
        row = dict(bytes=len(cls.raw), sha256=hashlib.sha256(cls.raw).hexdigest())
        cls.names = [closed.BASE+f'private-fixture/{i:05d}.json' for i in range(35601)]
        cls.inventory = dict(kind='axone_full_P7_authoring_projection', schema_version=1,
            configuration_files=35601, parent_count=310, scientific_cases=16740, group_count=1674,
            control_aliases=11, real_model_execution_performed=False, compiler_executed=False,
            scientific_P7_admitted=False, quantity_reservations_created=False,
            source_bytes=len(cls.raw)*35601, files={name: row for name in cls.names})

    def gate(self):
        documents, bound = fixture()
        return closed.closed_authoring(ref(closed.PUBLICATION), bound)

    def summary(self):
        return dict(original_files=35601, technical_members=1743, unchanged_scientific_files=33858,
            scientific_conditions_unchanged=16740, parent_bindings_unchanged=310, partial_numeric_parents=10,
            p6_full_numeric_completion=False, model_executed=False, compiler_executed=False, scientific_P7_admitted=False)

    def test_01_original_fixed_producer_closes_without_promoting_partial_P6(self):
        gate = self.gate()
        self.assertEqual(gate['inventory'], ref(closed.INVENTORY))
        self.assertFalse(gate['scientific_P7_admitted']); self.assertTrue(gate['original407_may_not_be_repeated'])

    def test_02_nonboolean_or_model_marker_refused(self):
        for field, value in (('complete', 1), ('models_executed', True), ('scientific_P7_admitted', True)):
            documents, bound = fixture(); documents[str(closed.PUBLICATION)][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                closed.closed_authoring(ref(closed.PUBLICATION), bound)

    def test_03_forced_live_failed_or_incomplete_owner_refused(self):
        for field, value in (('execution', 'running'), ('returncode', 1), ('all_processes_closed', False),
                             ('descendants_terminated', True), ('returncode', False)):
            documents, bound = fixture(); documents[str(closed.OWNER)]['owned_job'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                closed.closed_authoring(ref(closed.PUBLICATION), bound)

    def test_04_different_worker_or_owner_proof_link_refused(self):
        for mode in ('worker', 'link'):
            documents, bound = fixture(); owner = documents[str(closed.OWNER)]
            if mode == 'worker': owner['owned_job']['process_times']['creation_filetime'] = '1'
            else: owner['verification'] = ref(closed.PROOF, 2)
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                closed.closed_authoring(ref(closed.PUBLICATION), bound)

    def test_05_partial_or_total_counts_cannot_be_promoted(self):
        for field, value in (('p6_full_numeric_completion', True), ('partial_numeric_parents', 0),
                             ('complete_numeric_parents', 310), ('parent_count', 309), ('control_aliases', True)):
            documents, bound = fixture(); documents[str(closed.PROOF)][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                closed.closed_authoring(ref(closed.PUBLICATION), bound)

    def test_06_different_source_bin_or_projection_namespace_refused(self):
        for field, value in (('producer_root', 'e'*40), ('bin_commit', 'e'*40),
                             ('source_snapshot', r'C:\other'), ('projection_directory', r'C:\other')):
            documents, bound = fixture(); documents[str(closed.PROOF)][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                closed.closed_authoring(ref(closed.PUBLICATION), bound)

    def test_07_inventory_path_refused_before_any_large_inventory_read(self):
        documents, bound = fixture(); documents[str(closed.PROOF)]['projection_inventory'] = ref(closed.PROOF)
        with self.assertRaises(ValueError): closed.closed_authoring(ref(closed.PUBLICATION), bound)

    def test_08_full_inventory_header_count_and_types_are_required(self):
        for field, value in (('schema_version', True), ('configuration_files', 54), ('source_bytes', True),
                             ('quantity_reservations_created', True)):
            inventory = dict(self.inventory, **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                closed.read_projection(self.gate(), inventory, lambda name: self.raw)

    def test_09_path_escape_and_nonmembers_refused(self):
        for name in ('outside.json', closed.BASE+'../other.json', closed.BASE+'x//y.json',
                     closed.BASE+'x\\y.json', closed.BASE+'x:y.json', closed.BASE+'x.py'):
            with self.subTest(name=name), self.assertRaises(ValueError): closed.member(name)

    def test_10_every_member_is_read_including_last_unselected(self):
        read = []
        result = closed.read_projection(self.gate(), self.inventory,
            lambda name: (read.append(name), self.raw)[1])
        self.assertEqual(len(result), 35601); self.assertEqual(read, self.names)

    def test_11_last_member_hash_and_missing_member_are_refused(self):
        for mode in ('changed', 'missing'):
            def load(name):
                if name == self.names[-1]:
                    if mode == 'missing': raise FileNotFoundError(name)
                    return b'changed\n'
                return self.raw
            with self.subTest(mode=mode), self.assertRaises((ValueError, FileNotFoundError)):
                closed.read_projection(self.gate(), self.inventory, load)

    def invoke(self, *, reject_before=False, reject_after=False, mutate_summary=False):
        documents, bound = fixture(); documents[str(closed.INVENTORY)] = self.inventory
        calls = []
        def catalogue(publication):
            self.assertEqual(publication, ref(closed.PUBLISHER)); calls.append('catalogue'); return 'closed-boundary'
        def construct(original, boundary):
            self.assertEqual(len(original), 35601); self.assertEqual(boundary, 'closed-boundary')
            calls.append('construct'); summary = self.summary()
            if mutate_summary: summary['scientific_P7_admitted'] = True
            return {'new': b'{}\n'}, {'predecessor': b'{}\n'}, summary
        def recheck(*args):
            calls.append('recheck')
            if reject_before or (reject_after and 'write' in calls): raise ValueError('boundary changed')
        def write(*args): calls.append('write'); return 'private derivative'
        try:
            result = closed.prepare(ref(closed.PUBLICATION), bound=bound, load_original=lambda name: self.raw,
                closed_catalogue=catalogue, construct=construct, recheck=recheck, write=write)
        except Exception as error:
            return calls, error
        return calls, result

    def test_12_prewrite_mutation_prevents_any_derivative_write(self):
        calls, error = self.invoke(reject_before=True)
        self.assertIsInstance(error, ValueError); self.assertEqual(calls, ['catalogue', 'construct', 'recheck'])

    def test_13_closed_source_full_readback_then_constructor_and_two_rechecks(self):
        calls, result = self.invoke()
        self.assertEqual(calls, ['catalogue', 'construct', 'recheck', 'write', 'recheck'])
        self.assertEqual(result['output'], 'private derivative'); self.assertFalse(result['scientific_P7_admitted'])

    def test_14_scientific_equivalence_failure_prevents_write(self):
        calls, error = self.invoke(mutate_summary=True)
        self.assertIsInstance(error, ValueError); self.assertEqual(calls, ['catalogue', 'construct'])

    def test_15_postwrite_mutation_cannot_be_published_as_success(self):
        calls, error = self.invoke(reject_after=True)
        self.assertIsInstance(error, ValueError); self.assertEqual(calls, ['catalogue', 'construct', 'recheck', 'write', 'recheck'])


if __name__ == '__main__': unittest.main()
