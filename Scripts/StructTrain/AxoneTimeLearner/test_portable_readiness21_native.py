"""Pure artifact/role faults; these declarations are not neural observations."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
import portable_readiness21_native as p


def recipe():
    return dict(kind='axone_interleaved_packet_readiness_runtime_contract',schema_version=1,runtime_execution_allowed=True,
        compiled_root_commit=p.ROOT,expected_test_ids=list(p.TESTS),maximum_wall_seconds=p.WALL,maximum_memory_bytes=p.MEMORY,
        maximum_expected_primary_bytes=p.PRIMARY,ordinary_pulse_source=True,whole_packet_on_every_branch=True,
        interleaving_unit='safe_algorithm_step',strict_window_round_robin_verified=False,
        artifact_admission_required=True,source_subtree_reset_only_after_owned_packet_write=True,foreign_readiness_not_repaired=True,
        old_native17_repeated=False,old_native195_repeated=False,old_native216_repeated=False,full_P8_completed=False,independent_Cal_Test_required=True)


def terminal():
    return dict(kind=p.KIND,schema_version=1,compiled_root_commit=p.ROOT,source_commit=p.ROOT,execution_node=p.NODE,
        execution_scope=p.SCOPE,models_requested=True,models_executed=True,scientific_matrix_executed=False,
        classification_evaluated=False,expected_cases=21,selected_test_id=None,partition='all',original_recipe_record=p.RECIPE,
        bundle_index_record=p.INDEX,complete=True,native_checks_passed=True,gate=dict(validity='valid',assertion_status='passed'))


def claim():
    return dict(kind='axone_first_portable_readiness21_claim',schema_version=1,compiled_root_commit=p.ROOT,execution_node=p.NODE,
        expected_test_ids=list(p.TESTS),selected_test_id=None,maximum_wall_seconds=p.WALL,maximum_memory_bytes=p.MEMORY,
        maximum_primary_bytes=p.PRIMARY,original_recipe_record=p.RECIPE,bundle_index_record=p.INDEX,automatic_native_retry_allowed=False)


class Contract(unittest.TestCase):
    def test_old_compiled_version_is_never_admitted_as_the_new_gate(self):
        value=recipe();value['compiled_root_commit']='d23db61ea8a51d341b88c1be1fb756560437b141'
        with self.assertRaises(ValueError):p.recipe(value)
        value=claim();value['compiled_root_commit']='d23db61ea8a51d341b88c1be1fb756560437b141'
        with self.assertRaises(ValueError):p.claim(value)
        value=terminal();value['expected_cases']=17
        with self.assertRaises(ValueError):p.terminal(value)
    def test_readiness_ownership_and_independent_scientific_work_cannot_be_dropped(self):
        for key in ('artifact_admission_required','source_subtree_reset_only_after_owned_packet_write',
                    'foreign_readiness_not_repaired','old_native17_repeated','old_native195_repeated',
                    'old_native216_repeated','full_P8_completed','independent_Cal_Test_required'):
            value=recipe();value[key]=not value[key]
            with self.subTest(key=key),self.assertRaises(ValueError):p.recipe(value)
    def test_exact_original_recipe_has_twenty_one_full_names(self):self.assertEqual(p.recipe(recipe()),list(p.TESTS))
    def test_subset_reorder_and_replacement_are_rejected(self):
        for ids in (list(p.TESTS[:-1]),list(reversed(p.TESTS)),list(p.TESTS[:-1])+['Unrelated.Test']):
            value=recipe();value['expected_test_ids']=ids
            with self.subTest(ids=ids[:1]),self.assertRaises(ValueError):p.recipe(value)
    def test_first_native_limits_cannot_be_reduced(self):
        for key in ('maximum_wall_seconds','maximum_memory_bytes','maximum_expected_primary_bytes'):
            value=recipe();value[key]//=2
            with self.subTest(key=key),self.assertRaises(ValueError):p.recipe(value)
    def test_role_is_physical_engineering_and_not_cpp_metadata(self):
        self.assertTrue(p.terminal(terminal()))
        for key,value in (('kind','axone_cpp_metadata_native_gate'),('models_executed',False),('models_executed',1),
                          ('classification_evaluated',True),('scientific_matrix_executed',True)):
            document=terminal();document[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):p.terminal(document)
    def test_negative_terminal_keeps_unknown_model_execution(self):
        value=terminal();value.update(complete=False,native_checks_passed=False,models_executed=None,error='retained execution failure')
        self.assertTrue(p.terminal(value))
    def test_pass_requires_valid_actual_gate(self):
        for key,value in (('validity','incomplete'),('assertion_status','failed')):
            document=terminal();document['gate'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):p.terminal(document)
    def test_claim_rejects_retry_changed_node_or_different_bundle(self):
        self.assertTrue(p.claim(claim()))
        for key,value in (('automatic_native_retry_allowed',True),('execution_node','AQUA3060'),('bundle_index_record',p.RECIPE),('selected_test_id',p.TESTS[0])):
            document=claim();document[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):p.claim(document)

    def runtime_fixture(self):
        old=Path('C:/old/runtime');new=Path('C:/private/runtime');sdk=Path('C:/private/sdk');compiler=Path('C:/private/provenance/cl.exe')
        row=lambda path:dict(path=str(path),size=10,sha256='a'*64)
        template=dict(schema_version=2,source_closure={'root':{'head':p.ROOT,'status':''}},windows_source_root='C:/old/sdk',
            executable=row(old/'test.exe'),app_ini=row(old/'app.ini'),compiler=row(Path('C:/original/compiler/cl.exe')),
            resolved_libraries=[row(old/'Qt5Core.dll'),row(old/'platforms/qoffscreen.dll')],loaded_process_files=None,
            windows_backend=row(Path('C:/old/sdk/Scripts/StructTrain/TimeLearner/windows_process.py')),build_flags={'CMAKE_BUILD_TYPE':'Release'})
        records={str(path):row(path) for path in (new/'test.exe',new/'app.ini',new/'Qt5Core.dll',new/'platforms/qoffscreen.dll',compiler,
            sdk/'Scripts/StructTrain/TimeLearner/windows_process.py')}
        arguments=dict(sdk=sdk,runtime=new,compiler=compiler,file_record=lambda path:copy.deepcopy(records[str(path)]),
            producer_record={'sha256':'b'*64},policy_record={'sha256':'c'*64},git_directory=Path('C:/Git/cmd'))
        return template,records,arguments
    def test_runtime_keeps_all_compiled_hashes_and_nested_plugin_paths(self):
        template,_,arguments=self.runtime_fixture();before=copy.deepcopy(template);value=p.remap_runtime(template,**arguments)
        self.assertEqual(template,before)
        self.assertEqual(value['resolved_libraries'][1]['path'],str(Path('C:/private/runtime/platforms/qoffscreen.dll')))
        self.assertEqual(value['compiler']['sha256'],template['compiler']['sha256'])
        self.assertTrue(value['compiler_provenance_copy_only']);self.assertEqual(value['compiled_origin_compiler'],template['compiler'])
    def test_runtime_cannot_accept_changed_compiler_or_dll_bytes(self):
        for path in ('C:/private/provenance/cl.exe','C:/private/runtime/Qt5Core.dll'):
            template,records,arguments=self.runtime_fixture();records[str(Path(path))]['sha256']='f'*64
            with self.subTest(path=path),self.assertRaises(ValueError):p.remap_runtime(template,**arguments)
    def test_runtime_cannot_escape_the_original_runtime_directory(self):
        template,_,arguments=self.runtime_fixture();template['resolved_libraries'][0]['path']='C:/elsewhere/Qt5Core.dll'
        with self.assertRaises(ValueError):p.remap_runtime(template,**arguments)

    def seal_fixture(self,root):
        spec=importlib.util.spec_from_file_location('portable_readiness21_seal_fixture',Path(__file__).with_name('Seal-Server15Attempt.py'))
        seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
        raw=(json.dumps(claim())+'\n').encode();(root/'first-native-claim.json').write_bytes(raw)
        document=terminal();document['first_native_claim_record']=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        (root/'result.json').write_text(json.dumps(document))
        return seal
    def temporary(self):
        base=Path(os.environ['AXONE_PORTABLE_NATIVE_FIXTURES']).resolve(strict=True)
        temporary=tempfile.TemporaryDirectory(dir=base);root=Path(temporary.name).resolve()
        self.assertTrue(root.is_relative_to(base));self.addCleanup(temporary.cleanup);return root
    def test_sealer_cannot_promote_a_pass_without_actual_process_capture(self):
        root=self.temporary();seal=self.seal_fixture(root)
        with self.assertRaisesRegex(RuntimeError,'actual_process_required'):seal.terminal(root,'native')
    def test_sealer_requires_the_exact_unsplit_native_specification(self):
        root=self.temporary();seal=self.seal_fixture(root);process=root/'native-gate/process';process.mkdir(parents=True)
        (process/'result.json').write_text(json.dumps(dict(kind='timelearner_windows_process_result',all_processes_closed=True,
            execution='completed',validity='valid',runtime_provenance='loaded_files_captured',cooperative_capture='completed')))
        specification=dict(schema_version=7,expected_test_ids=list(p.TESTS),maximum_wall_seconds=p.WALL,
            process_limits=dict(memory_bytes=p.MEMORY,maximum_processes=8),cooperative_runtime_capture=True)
        (root/'native-gate/specification.json').write_text(json.dumps(specification))
        self.assertEqual(seal.terminal(root,'native')['execution_scope'],p.SCOPE)
        specification['expected_test_ids'].pop();(root/'native-gate/specification.json').write_text(json.dumps(specification))
        with self.assertRaisesRegex(RuntimeError,'exact_native_specification_required'):seal.terminal(root,'native')
