"""Source-only routing fixtures; none supplies an admitted scientific parent."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import accounted_parent_catalog as a
import bind_robustness_batches as b
import retained_p7_parent as retained
import robustness_native_contract as native
import robustness_runtime_projection as runtime
import test_accounted_parent_catalog as catalogue_fixture
from test_accounted_parent_catalog import pointer
from test_retained_p7_parent import declaration as composite_declaration


def reference():
    return dict(kind=a.REFERENCE,schema_version=1,parent_count=310,complete_numeric_parent_count=300,
        partial_numeric_parent_count=10,p6_full_numeric_completion=False,original_runtime_uncertainty_preserved=True,
        reader_producer_root='a'*40,pointer=pointer('accounted-routing'))


def cpp_fixture():
    """Explicitly synthetic producer fields for the C++ contract fixture only."""
    catalogue_fixture.AccountedCatalogue.setUpClass()
    value=copy.deepcopy(catalogue_fixture.AccountedCatalogue.fixture)
    value.update(reader_producer_root=reference()['reader_producer_root'],reader_canonical_lf_sha256='b'*64)
    return value


class AccountedRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=Path(os.environ['AXONE_READER_SOURCE_ROOT'])
        cls.reference=reference();cls.inputs=b.source_inputs(cls.source)
        cls.bindings=[dict(kind='axone_robustness_frozen_parent_binding',schema_version=1,model_id=name,
            source_family=family,span_ms=span,classifier_accepted_before_test=False)
            for name,(family,span) in sorted(b.expected_parents().items())]
        cls.files=b.declaration_files(cls.bindings,cls.inputs,accounted_reference=cls.reference)
        cls.selection=native.selectors(cls.files.__getitem__)
        cls.shared=[native.canonical_record(name,(cls.source/name).read_bytes()) for name in native.OWN]
        cls.recipes=[native.recipe(cls.load,cls.shared,i,cls.selection) for i in range(66)]
        catalogue_fixture.AccountedCatalogue.setUpClass();cls.catalogue=catalogue_fixture.AccountedCatalogue.fixture

    @classmethod
    def load(cls,name):return cls.files[name] if name in cls.files else (cls.source/name).read_bytes()

    def composite(self):
        value=composite_declaration()
        value['retained_parent_evidence']['completed_main_catalog']=copy.deepcopy(self.reference)
        return value

    def test_01_exact_reference_rejects_extra_missing_and_promoted_fields(self):
        a.reference_contract(self.reference)
        for value in (dict(self.reference,complete=True),{k:v for k,v in self.reference.items() if k!='p6_full_numeric_completion'},
                      dict(self.reference,p6_full_numeric_completion=True)):
            with self.subTest(value=value),self.assertRaises(ValueError):a.reference_contract(value)

    def test_02_new_reference_is_accepted_by_composite_shape(self):
        retained.shape(self.composite())
        with self.assertRaises(ValueError):a.legacy.reference_contract(self.reference)

    def test_03_all310_and16740_share_one_explicit_reference(self):
        index=json.loads(self.files[b.OUTPUT+'index.json']);manifest=json.loads(self.files[b.OUTPUT+'manifest.json'])
        self.assertEqual((index['model_count'],index['task_count'],len(index['shards'])),(310,16740,66))
        self.assertEqual(index['accounted_parent_catalog'],self.reference)
        self.assertEqual(manifest['accounted_parent_catalog'],self.reference)
        conditions=[json.loads(raw) for name,raw in self.files.items() if name.startswith(b.OUTPUT+'conditions/')]
        self.assertEqual(len(conditions),16740)
        self.assertTrue(all(v['accounted_parent_catalog']==self.reference for v in conditions))
        self.assertEqual({v['model_id'] for v in conditions},set(b.expected_parents()))

    def test_04_all66_recipes_retain_the_reference_and_complete_inventory(self):
        ids=[]
        for recipe in self.recipes:
            self.assertEqual(recipe['accounted_parent_catalog'],self.reference)
            self.assertLessEqual(len(json.dumps(recipe).encode()),1024**2)
            ids.extend(native.declared_tests(recipe))
        self.assertEqual(len(ids),16740);self.assertEqual(len(set(ids)),16740)

    def test_05_composite_inner_reference_cannot_be_implicit_or_different(self):
        value=self.composite()
        for outer in (None,dict(self.reference,reader_producer_root='b'*40)):
            with self.subTest(outer=outer),self.assertRaisesRegex(ValueError,'same_accounted_composite_reference'):
                b.declaration_files([value],self.inputs,b.ENGINEERING,outer)
        files=b.declaration_files([value],self.inputs,b.ENGINEERING,self.reference)
        self.assertEqual(json.loads(files[b.OUTPUT+'index.json'])['accounted_parent_catalog'],self.reference)

    def test_06_changed_or_missing_condition_reference_refuses_recipe(self):
        for setting in (None,dict(self.reference,reader_producer_root='b'*40)):
            files=dict(self.files);selected=copy.deepcopy(self.selection);task=selected[1][0]['tasks'][0]
            name=task['record']['workspace_path'];value=json.loads(files[name])
            if setting is None:value.pop('accounted_parent_catalog')
            else:value['accounted_parent_catalog']=setting
            files[name]=b.encode(value);task['record']=b.record(name,files[name])
            def load(path):return files[path] if path in files else (self.source/path).read_bytes()
            with self.subTest(setting=setting),self.assertRaisesRegex(ValueError,'same_catalogue_in_every_task'):
                native.recipe(load,self.shared,0,selected)

    def test_07_runtime_projection_preserves_reference_and_guard_rejects_substitution(self):
        recipe=self.recipes[0];name=recipe['bound_condition_ids'][0]
        original=json.loads(self.files[b.OUTPUT+'conditions/'+name+'.json'])
        policy=dict(registry_directory=r'C:\Projects\nmsdk-axone-control\unit-P7-capacity',capability_record=dict(bytes=3,sha256='0'*64))
        external=[dict(name='archive_marker',path=b.DATA+r'\archive.root.json',bytes=3,sha256='1'*64),
                  dict(name='P7_capacity_policy',path=policy['registry_directory']+r'\capability.json',bytes=3,sha256='0'*64)]
        condition=runtime.compose(original,'0'*40,'1'*40,policy,external)
        native.condition_valid(recipe,condition,native.PREFIX+name)
        changed=dict(condition,accounted_parent_catalog=dict(self.reference,reader_producer_root='b'*40))
        with self.assertRaisesRegex(ValueError,'same_runtime_catalogue'):native.condition_valid(recipe,changed,native.PREFIX+name)

    def test_08_new_global_route_requires_real_handoff_and_retains_all_external_controls(self):
        controls={key:dict(path='E:/unit/'+key+'.json') for key in ('queue','owner','plan','authority_source','authority_qualification','authority_qualification_owner')}
        finals=[dict(path='E:/unit/final'+str(i)+'.json') for i in range(24)]
        proof=dict(manifest_relative='Seals/unit/manifest.json',attempt_relative='Analysis/unit')
        with patch.object(a,'handoff',return_value=dict(control_records=controls,finalizer_records=finals)) as handoff,\
             patch.object(a,'archive_pointer',return_value=proof),patch.object(retained,'input_adapter',return_value='input-adapter'),\
             patch.object(native.h,'member',side_effect=lambda root,name:root/name):
            paths=native.completed_main_inputs(b.FULL,self.reference,Path('E:/unit'),'output-adapter')
            handoff.assert_called_once_with(Path('E:/unit'),self.reference,'output-adapter','input-adapter')
        self.assertEqual(len(paths),33)
        self.assertEqual(sum(name.startswith('P7_accounted_finalizer_') for name in paths),24)

    def test_09_full_route_without_new_reference_retains_strict_legacy_guard(self):
        with patch.object(a.legacy,'prerequisites',side_effect=ValueError('legacy full260 not complete')) as strict:
            with self.assertRaisesRegex(ValueError,'legacy full260 not complete'):native.completed_main_inputs(b.FULL)
            strict.assert_called_once_with()
        self.assertEqual(native.completed_main_inputs(b.ENGINEERING),{})

    def test_10_handoff_errors_and_missing_context_never_become_admission(self):
        with self.assertRaisesRegex(ValueError,'accounted_handoff_context'):native.completed_main_inputs(b.FULL,self.reference)
        with patch.object(a,'handoff',side_effect=ValueError('actual catalogue not closed')),patch.object(retained,'input_adapter',return_value=None):
            with self.assertRaisesRegex(ValueError,'actual catalogue not closed'):
                native.completed_main_inputs(b.FULL,self.reference,Path('E:/unit'),object())

    def test_11_composite_catalogue_selection_preserves_all_original_outcomes(self):
        row=next(r for r in self.catalogue['parents'] if r['evidence_kind']=='retained_composite')
        result=retained.catalog_case(self.catalogue,row['model_id'],row['retained_outcome']['references'])
        self.assertEqual(result,row['retained_outcome']);self.assertFalse(result['original_native_execution_verified'])

    def test_12_partial210_progress_is_not_an_admissible_catalogue(self):
        row=self.catalogue['parents'][0];progress=copy.deepcopy(self.catalogue)
        progress.update(kind='axone_accounted_parent_inventory_progress',all_parent_models_accounted=False,parents=progress['parents'][:210])
        with self.assertRaises(ValueError):retained.catalog_case(progress,row['model_id'],row['retained_outcome']['references'])
        with self.assertRaises(ValueError):a.selected(progress,row['model_id'])

    def test_13_selected_composite_still_requires_full_archive_verification(self):
        value=self.composite()
        with tempfile.TemporaryDirectory() as temporary,patch.object(retained,'input_adapter',return_value=object()),\
             patch.object(retained,'catalog_handoff',return_value={}),patch.object(retained.c,'pointer',return_value={'attempt_relative':'Analysis/unit'}),\
             patch.object(retained.c,'member',side_effect=lambda root,name:root/name),\
             patch.object(retained.c,'record',return_value={}),patch.object(retained.c,'read',return_value={}),\
             patch.object(retained,'catalog_case',return_value={}),patch.object(retained,'read_parent',side_effect=ValueError('selected full audit reached')) as selected:
            with self.assertRaisesRegex(ValueError,'selected full audit reached'):retained.admit(Path(temporary),value,{},object(),object())
            self.assertIs(selected.call_args.kwargs['full'],True)

    def test_14_old_binding_generation_has_no_new_implicit_reference(self):
        files=b.declaration_files([self.bindings[0]],self.inputs,b.ENGINEERING)
        self.assertNotIn('accounted_parent_catalog',json.loads(files[b.OUTPUT+'index.json']))
        self.assertNotIn('accounted_parent_catalog',json.loads(files[b.OUTPUT+'manifest.json']))

    def test_15_cpp_fixture_has_explicit_synthetic_producer_binding(self):
        value=cpp_fixture();a.inventory(value)
        self.assertEqual(value['reader_producer_root'],reference()['reader_producer_root'])
        self.assertEqual(value['reader_canonical_lf_sha256'],'b'*64)
        self.assertFalse(value['p7_matrix_admitted'])


if __name__=='__main__':unittest.main()
