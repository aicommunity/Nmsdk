"""Full-source build admission counterexamples; no compiler or model fixtures."""
import copy
import hashlib
import json
import unittest

import full_bound_p7_build as full
import closed_p7_projection as original


def raw(value): return (json.dumps(value, sort_keys=True, separators=(',', ':'))+'\n').encode()
def content(value): return dict(bytes=len(value), sha256=hashlib.sha256(value).hexdigest())
def ref(path): return dict(path=str(path), bytes=1, sha256='a'*64)
def oid(value): return hashlib.sha1(b'blob '+str(len(value)).encode()+b'\0'+value).hexdigest()


def closures():
    own = dict(root_commit='a'*40, bin_commit='b'*40)
    base = {'root': dict(head=full.BASE_ROOT, status=''),
            'Bin': dict(head='e079fc8d44b29ae2434548ba9eafe65a06f2b8a9',
                        recorded_gitlink='e079fc8d44b29ae2434548ba9eafe65a06f2b8a9', status='')}
    base.update({name: dict(head=sha, recorded_gitlink=sha, status='') for name, sha in full.LIBRARIES.items()})
    execution = copy.deepcopy(base); execution['root']['head'] = own['root_commit']
    execution['Bin'].update(head=own['bin_commit'], recorded_gitlink=own['bin_commit'])
    return own, execution, base


def closed_fixture():
    marker = dict(kind='axone_closed_full_P7_compute_derivative_publication', complete=True,
        owner=ref(full.OWNER), verification=ref(full.PROOF), models_executed=False,
        compiler_executed=False, scientific_P7_admitted=False)
    owner = dict(complete=True, finished=True, models_executed=False, scientific_P7_admitted=False,
        verification=ref(full.PROOF), owned_job=dict(execution='completed', validity='valid', returncode=0,
            all_processes_closed=True, descendants_terminated=False,
            process_times=dict(creation_filetime=full.WORKER_FT)))
    proof = dict(complete=True, finished=True, original407_projection_unchanged=True,
        full35601_original_files_read_back=True, compiled_sdk_unchanged=True, source_only_derivative=True,
        publication_to_Git_still_required=True, compiler_executed=False, models_executed=False,
        scientific_P7_admitted=False, original407_repeated=False, p6_full_numeric_completion=False,
        actual_full_bound_build_executed=False, producer_root=full.PRODUCER_ROOT, bin_commit=full.PRODUCER_BIN,
        scientific_files_unchanged=33858, scientific_conditions_unchanged=16740, parent_bindings_unchanged=310,
        partial_numeric_parents=10, control_aliases=11, original407_publication=ref(original.PUBLICATION),
        output=dict(projection_directory=str(full.PROJECTION), configuration_files=35602,
            inventory=ref(full.INVENTORY), predecessor_record={}))
    documents = {str(full.PUBLICATION): marker, str(full.OWNER): owner, str(full.PROOF): proof}
    prior = dict(original375_publication=ref(original.PUBLISHER), records=[ref(original.PUBLICATION)])
    return documents, prior


class FullBoundP7Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Full cardinality; these tiny metadata are not scientific configurations.
        reference = dict(p6_full_numeric_completion=False)
        cls.files = {full.P7+f'private-fixture/{i:05d}.json': b'{}\n' for i in range(35599)}
        cls.files[full.INDEX] = raw(dict(scope='all-310-parents-v1', model_count=310, task_count=16740,
                                         accounted_parent_catalog=reference))
        cls.files[full.CONTROL] = raw(dict(private_fixture=True))
        cls.files[full.PRED] = raw(dict(schema_version=5, accounted_parent_catalog=reference,
                                        accounted_publication_record=ref(original.PUBLISHER)))
        cls.refs = {name: content(value) for name, value in cls.files.items()}
        predecessor = dict(workspace_path=full.PRED, **cls.refs[full.PRED])
        cls.summary = dict(unchanged_scientific_files=33858, scientific_conditions_unchanged=16740,
            parent_bindings_unchanged=310, partial_numeric_parents=10, p6_full_numeric_completion=False,
            scientific_P7_admitted=False, source_predecessor_record=predecessor)
        cls.inventory = dict(kind='axone_full_P7_compute_derivative_projection', schema_version=1,
            configuration_files=35602, original407_publication=ref(original.PUBLICATION),
            scientific_P7_admitted=False, models_executed=False, compiler_executed=False,
            files=cls.refs, source_bytes=sum(row['bytes'] for row in cls.refs.values()), derivative_summary=cls.summary)
        cls.gate = dict(original407_publication=ref(original.PUBLICATION), original375_publication=ref(original.PUBLISHER),
                        predecessor_record=predecessor)

    def admit(self, files=None, inventory=None, git=None):
        files = self.files if files is None else files
        return full.admitted_data(self.gate, self.inventory if inventory is None else inventory,
            files.__getitem__, (lambda name: oid(files[name])) if git is None else git)

    def test_01_execution_closure_has_exactly_the_six_compiled_library_links(self):
        own, execution, base = closures(); result = full.execution_identity(own, execution, base)
        self.assertEqual(len(result['compiled_library_links']), 6)
        self.assertEqual(result['execution_root'], own['root_commit']); self.assertFalse(result['full_current_sdk_rebuilt'])

    def test_02_current_P8_Pulse_link_cannot_be_called_compiled686(self):
        own, execution, base = closures()
        execution['Libraries/Nmsdk-PulseLib'].update(head='d49712ed16573205f2a53e7b7af88312f5d8dd46',
            recorded_gitlink='d49712ed16573205f2a53e7b7af88312f5d8dd46')
        with self.assertRaisesRegex(ValueError, 'six_compiled'): full.execution_identity(own, execution, base)

    def test_03_dirty_unrecorded_missing_and_extra_modules_refused(self):
        for mode in ('dirty', 'unrecorded', 'missing', 'extra'):
            own, execution, base = closures()
            if mode == 'dirty': execution['Rdk']['status'] = ' M source.cpp'
            elif mode == 'unrecorded': execution['Rdk']['recorded_gitlink'] = 'e'*40
            elif mode == 'missing': execution.pop('Rdk')
            else: execution['Foreign'] = dict(head='e'*40, status='')
            with self.subTest(mode=mode), self.assertRaises(ValueError): full.execution_identity(own, execution, base)

    def test_04_wrong_compiled_base_or_data_root_refused(self):
        for mode in ('base', 'root', 'bin'):
            own, execution, base = closures()
            if mode == 'base': base['root']['head'] = 'e'*40
            elif mode == 'root': execution['root']['head'] = 'e'*40
            else: execution['Bin'].update(head='e'*40, recorded_gitlink='e'*40)
            with self.subTest(mode=mode), self.assertRaises(ValueError): full.execution_identity(own, execution, base)

    def closed(self, documents=None, prior=None):
        docs, old = closed_fixture(); documents = docs if documents is None else documents
        return full.closed_derivative(ref(full.PUBLICATION), lambda r: documents[r['path']],
                                      lambda r: old if prior is None else prior)

    def test_05_original410_and_original407_are_explicit_closed_inputs(self):
        gate = self.closed()
        self.assertEqual(gate['inventory'], ref(full.INVENTORY))
        self.assertEqual(gate['original375_publication'], ref(original.PUBLISHER)); self.assertFalse(gate['scientific_P7_admitted'])

    def test_06_failed_forced_live_or_different_worker_cannot_supply_data(self):
        for field, value in (('execution', 'running'), ('returncode', 1), ('descendants_terminated', True)):
            documents, unused = closed_fixture(); documents[str(full.OWNER)]['owned_job'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): self.closed(documents)
        documents, unused = closed_fixture()
        documents[str(full.OWNER)]['owned_job']['process_times']['creation_filetime'] = '1'
        with self.assertRaises(ValueError): self.closed(documents)

    def test_07_different_source_projection_or_inventory_path_refused(self):
        for mode in ('root', 'directory', 'inventory'):
            documents, unused = closed_fixture(); proof = documents[str(full.PROOF)]
            if mode == 'root': proof['producer_root'] = 'e'*40
            elif mode == 'directory': proof['output']['projection_directory'] = r'C:\other'
            else: proof['output']['inventory'] = ref(full.PROOF)
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.closed(documents)

    def test_08_partial_P6_and_full_task_counts_cannot_be_promoted_or_reduced(self):
        for key, value in (('partial_numeric_parents', 0), ('scientific_conditions_unchanged', 54),
                           ('p6_full_numeric_completion', True), ('parent_bindings_unchanged', True)):
            documents, unused = closed_fixture(); documents[str(full.PROOF)][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): self.closed(documents)

    def test_09_full_inventory_header_count_and_source_total_required(self):
        for key, value in (('schema_version', True), ('configuration_files', 54), ('source_bytes', 1), ('models_executed', True)):
            inventory = dict(self.inventory, **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError): self.admit(inventory=inventory)

    def test_10_every_config_is_compared_to_published_Bin_including_last(self):
        names = []
        admitted = self.admit(git=lambda name: (names.append(name), oid(self.files[name]))[1])
        self.assertEqual(names, list(self.files)); self.assertEqual(admitted['configuration_files'], 35602)
        self.assertEqual(admitted['listing']['index_record']['workspace_path'], full.INDEX)
        self.assertFalse(admitted['scientific_P7_admitted'])

    def test_11_late_unpublished_Git_blob_refused(self):
        last = list(self.files)[-1]
        with self.assertRaisesRegex(ValueError, 'not_exactly_published'):
            self.admit(git=lambda name: 'e'*40 if name == last else oid(self.files[name]))

    def test_12_late_changed_physical_config_refused(self):
        files = dict(self.files); files[full.PRED] += b' '
        with self.assertRaisesRegex(ValueError, 'physical_source_changed'): self.admit(files=files)

    def test_13_old_schema_cannot_replace_the_closed310_boundary(self):
        files = dict(self.files); value = json.loads(files[full.PRED]); value['schema_version'] = 4; files[full.PRED] = raw(value)
        refs = dict(self.refs, **{full.PRED: content(files[full.PRED])})
        predecessor = dict(workspace_path=full.PRED, **refs[full.PRED])
        inventory = dict(self.inventory, files=refs, source_bytes=sum(r['bytes'] for r in refs.values()),
                         derivative_summary=dict(self.summary, source_predecessor_record=predecessor))
        gate = dict(self.gate, predecessor_record=predecessor)
        with self.assertRaisesRegex(ValueError, 'accounted310_boundary'):
            full.admitted_data(gate, inventory, files.__getitem__, lambda name: oid(files[name]))

    def policy(self):
        own, execution, base = closures(); identity = full.execution_identity(own, execution, base)
        template = dict(compiled_base_root=full.BASE_ROOT, test_bodies_allowed=False, training_allowed=False,
            calibration_allowed=False, compiler='unchanged-cl.exe', compiler_environment_record={'saved': True},
            limits=dict(memory_bytes=6*1024**3), compiler_lifecycle_qualification={'old_source_records': True})
        return template, full.build_policy(template, own, {'frozen': True}, identity, self.admit())

    def test_14_compiler_lifecycle_environment_and_flags_are_preserved(self):
        template, policy = self.policy()
        for key in ('compiler', 'compiler_environment_record', 'limits', 'compiler_lifecycle_qualification'):
            self.assertEqual(policy[key], template[key])
        self.assertTrue(policy['full_bound_build_allowed']); self.assertEqual(policy['corpus_scopes'], full.common.SCOPES)
        self.assertFalse(policy['full_P7_accepted']); self.assertFalse(policy['global_accounted_catalog_supplied'])

    def test_15_common_namespace_is_tied_to_the_exact_published_Bin(self):
        template, policy = self.policy()
        self.assertEqual(policy['common_corpus']['bin_commit'], 'b'*40)
        self.assertEqual(policy['common_corpus']['directory'], r'C:\Projects\axp7-bbbbbbbbbbbb-01')

    def test_16_training_enabled_or_retained_preparation_cannot_become_full_build(self):
        own, execution, base = closures(); identity = full.execution_identity(own, execution, base)
        for key, value in (('training_allowed', True), ('retained_preparation', {})):
            template = dict(compiled_base_root=full.BASE_ROOT, test_bodies_allowed=False,
                            training_allowed=False, calibration_allowed=False, **({} if key == 'training_allowed' else {key: value}))
            template[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                full.build_policy(template, own, {}, identity, self.admit())

    def test_17_failed_source_admission_never_reaches_compiler(self):
        called = []
        def fail(): raise ValueError('not published')
        with self.assertRaisesRegex(ValueError, 'not published'):
            full.execute(prepare=fail, compile_and_list=lambda _: called.append('compile'), recheck=lambda _: called.append('recheck'))
        self.assertEqual(called, [])

    def test_18_success_and_postcompile_change_use_one_compile_without_retry(self):
        for changed in (False, True):
            called = []
            result = dict(complete=True, new_native_TU_compiled=True, new_executable_linked=True,
                compiled_base_root=full.BASE_ROOT, test_bodies_executed=False, training_performed=False,
                calibration_performed=False, model_calculate_calls=0, full_P7_accepted=False,
                linked_bound_p7_inventory=dict(complete=True, scientific_cases=16740, control_cases=11,
                    total_cases=16751, test_bodies_executed=False, scientific_P7_admitted=False))
            def recheck(_):
                called.append('recheck')
                if changed and called.count('recheck') == 2: raise ValueError('source changed after compile')
            def build(_): called.append('compile'); return result
            if changed:
                with self.assertRaisesRegex(full.CompletedBuildReadbackFailure, 'after compile') as caught:
                    full.execute(prepare=lambda: 'admitted', compile_and_list=build, recheck=recheck)
                self.assertEqual(caught.exception.completed_build_result, result)
            else: self.assertEqual(full.execute(prepare=lambda: 'admitted', compile_and_list=build, recheck=recheck), result)
            self.assertEqual(called, ['recheck', 'compile', 'recheck'])


if __name__ == '__main__': unittest.main()
