"""Frozen-source and full registration counterexamples, never model fixtures."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import native_extension_sources as source
import native_test_extension as extension
import p7_build_listing as listing


def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def frozen():
    ref=lambda name:dict(path=name,bytes=1,sha256='f'*64)
    selected=dict(kind='axone_closed_cpp_test_scope',schema_version=1,root_commit=source.CPP_ROOT,
        bin_commit=source.CPP_BIN,scope=source.SCOPE,tree_oid='c'*40,accepted_owner=ref('owner'),
        accepted_proof=ref('proof'),accepted_inventory=ref('inventory'))
    owner=dict(finished=True,complete=True,verification=ref('proof'),owned_job=dict(execution='completed',
        returncode=0,validity='valid',all_processes_closed=True,descendants_terminated=False))
    proof=dict(kind='axone_composite_native_test_extension_build',complete=True,root_commit=source.CPP_ROOT,
        bin_commit=source.CPP_BIN,compiled_base_root=source.BASE_ROOT,base_sdk_unchanged=True,
        base_build_inputs_unchanged=True,new_native_TU_compiled=True,new_executable_linked=True,
        linked_cold_import_cases=10,test_bodies_executed=False,actual_cold_import_executed=False,
        model_calculate_calls=0,full_P7_accepted=False)
    data=dict(owner=owner,proof=proof,inventory=dict(root={source.SCOPE+'/fixture.cpp':dict(bytes=3,sha256='d'*64)}))
    return dict(root_commit='a'*40,bin_commit='b'*40),dict(frozen_test_source=selected,bound_p7_listing={}),data


def select(own,policy,data):
    return source.select(own,policy,bound=lambda ref:data[ref['path']],tree=lambda *_:'c'*40,
                         gitlink=lambda *_:source.CPP_BIN)


def files():
    data={}
    reference=dict(kind='axone_accounted_frozen_parent_catalog_reference',schema_version=1,parent_count=310,
                   complete_numeric_parent_count=300,partial_numeric_parent_count=10,p6_full_numeric_completion=False)
    names=sorted(name+f'__batch{i:03d}' for name in listing.model_ids() for i in range(54))
    tasks=[]
    for ordinal,name in enumerate(names):
        value=dict(kind='axone_robustness_window_batch_configuration',schema_version=1,
            runtime_execution_allowed=True,id=name,model_id=name.rsplit('__',1)[0],
            samples=600000 if ordinal==len(names)-1 else 30001,root_windows=1,accounted_parent_catalog=reference)
        path=listing.BASE+'window-batches-v1/conditions/'+name+'.json';data[path]=encoded(value)
        tasks.append(dict(id=name,record=listing.record(path,data[path])))
    shards=[]
    for offset in range(0,len(tasks),256):
        path=listing.BASE+f'window-batches-v1/shards/shard{offset//256:03d}.json'
        data[path]=encoded(dict(kind='axone_robustness_runtime_task_shard',schema_version=1,tasks=tasks[offset:offset+256]))
        shards.append(listing.record(path,data[path]))
    index=dict(kind='axone_robustness_runtime_index',schema_version=1,runtime_execution_allowed=True,
        scope=listing.FULL,model_count=310,task_count=16740,shards=shards,accounted_parent_catalog=reference)
    data[listing.INDEX]=encoded(index);index_record=listing.record(listing.INDEX,data[listing.INDEX])
    control=dict(kind='axone_robustness_window_control_plan',schema_version=1,runtime_execution_allowed=True,
        engineering_only=True,primary_scientific_replicates=0,case_ids=listing.ALIASES,parallel_workers=10,
        source_scope=listing.FULL,source_model_count=310,source_task_count=16740,source_index_record=index_record,
        selection_rule='maximum_samples_then_windows_then_case_id',controlled_condition_id=names[-1],
        condition_record=tasks[-1]['record'],samples_per_case=600000,windows_per_case=1,
        same_physical_run_id_for_all_aliases=names[-1])
    data[listing.CONTROL]=encoded(control)
    specification=dict(kind='axone_full_bound_p7_listing',schema_version=1,index_record=index_record,
        control_plan_record=listing.record(listing.CONTROL,data[listing.CONTROL]))
    return data,specification,names


def listing_text(selected):
    grouped={}
    for name in selected['scientific_ids']+selected['control_ids']:
        suite,case=name.split('.');grouped.setdefault(suite,[]).append(case)
    return ''.join(suite+'.\n'+''.join('  '+case+'\n' for case in cases) for suite,cases in grouped.items())


def replace_index(data,spec,value):
    data[listing.INDEX]=encoded(value);spec['index_record']=listing.record(listing.INDEX,data[listing.INDEX])
    control=json.loads(data[listing.CONTROL]);control['source_index_record']=spec['index_record']
    replace_control(data,spec,control)


def replace_control(data,spec,value):
    data[listing.CONTROL]=encoded(value);spec['control_plan_record']=listing.record(listing.CONTROL,data[listing.CONTROL])


class BoundP7BuildSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data,cls.spec,cls.names=files()
        cls.selected=listing.plan(cls.spec,cls.data.__getitem__)
        cls.text=listing_text(cls.selected)

    def test_legacy_source_choice_does_not_read_split_proofs(self):
        def unexpected(*_):raise AssertionError('legacy split access')
        result=source.select(dict(root_commit='a'*40,bin_commit='b'*40),{},bound=unexpected,tree=unexpected,gitlink=unexpected)
        self.assertEqual(result['cpp_root_commit'],'a'*40);self.assertFalse(result['frozen_cpp_scope_reused'])

    def test_control_cpp_and_data_roots_are_explicit_and_distinct(self):
        own,policy,data=frozen();result=select(own,policy,data)
        self.assertEqual(result['control_root_commit'],'a'*40)
        self.assertEqual(result['cpp_root_commit'],source.CPP_ROOT)
        self.assertEqual(result['bin_commit'],'b'*40)
        self.assertFalse(result['source_selection_is_native_admission'])

    def test_one_sided_mode_cannot_silently_change_old_builds(self):
        for field in ('frozen_test_source','bound_p7_listing'):
            own,policy,data=frozen();del policy[field]
            with self.subTest(field=field),self.assertRaises(ValueError):select(own,policy,data)

    def test_unknown_cpp_tree_or_gitlink_rejected(self):
        own,policy,data=frozen()
        for key in ('tree','gitlink'):
            callbacks=dict(bound=lambda ref:data[ref['path']],tree=lambda *_:'c'*40,gitlink=lambda *_:source.CPP_BIN)
            callbacks[key]=lambda *_:'e'*40
            with self.subTest(key=key),self.assertRaises(ValueError):source.select(own,policy,**callbacks)

    def test_failed_or_forced_or_wrong_original_build_cannot_supply_cpp(self):
        for section,key,value in (('owner','complete',False),('proof','root_commit','a'*40),
                                  ('proof','model_calculate_calls',1)):
            own,policy,data=frozen();data[section][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):select(own,policy,data)
        own,policy,data=frozen();data['owner']['owned_job']['descendants_terminated']=True
        with self.assertRaises(ValueError):select(own,policy,data)

    def test_fresh_materialized_cpp_must_equal_entire_accepted_scope(self):
        own,policy,data=frozen();selected=select(own,policy,data);cpp=data['inventory']['root']
        self.assertNotIn('expected_cpp_files',source.materialized(selected,cpp))
        with self.assertRaises(ValueError):source.materialized(selected,{})

    def test_disabled_bound_build_stops_before_output_or_resource_preparation(self):
        own,policy,data=frozen();policy['full_bound_build_allowed']=False
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'not-created'
            with patch.object(extension,'extension_sources',return_value=select(own,policy,data)),\
                 patch.object(extension,'resource_admission',side_effect=AssertionError('resource reached')):
                with self.assertRaisesRegex(AssertionError,'bound_build_not_admitted'):
                    extension.build(own,policy,output,None,None,None)
            self.assertFalse(output.exists())

    def test_real_builder_selector_forwards_frozen_cpp_root(self):
        own,policy,data=frozen()
        def git(_,repo,*arguments):
            return ((source.CPP_BIN if arguments[-1].endswith(':Bin') else 'c'*40)+'\n').encode()
        with patch.object(extension,'record',return_value=dict(bytes=1,sha256='f'*64)),\
             patch.object(extension,'read',side_effect=lambda name,*_:data[name]),patch.object(extension,'git',side_effect=git):
            result=extension.extension_sources(own,policy,None,Path('.'))
        self.assertEqual(result['cpp_root_commit'],source.CPP_ROOT)
        self.assertEqual(result['control_root_commit'],own['root_commit'])

    def test_full_310_by_54_plus_eleven_linked_inventory(self):
        self.assertEqual(len(self.selected['scientific_ids']),16740)
        self.assertEqual(len(self.selected['control_ids']),11)
        result=listing.audit(self.text,self.selected)
        self.assertEqual(result['total_cases'],16751)
        self.assertFalse(result['test_bodies_executed']);self.assertFalse(result['scientific_P7_admitted'])

    def test_corrupt_last_condition_is_read_even_if_other_sources_match(self):
        data=dict(self.data);path=listing.BASE+'window-batches-v1/conditions/'+self.names[-1]+'.json'
        data[path]+=b' '
        with self.assertRaises(ValueError):listing.plan(self.spec,data.__getitem__)

    def test_missing_shard_and_duplicate_late_task_cannot_shrink_full_scope(self):
        data=dict(self.data);spec=copy.deepcopy(self.spec);index=json.loads(data[listing.INDEX])
        index['shards'].pop();replace_index(data,spec,index)
        with self.assertRaises(ValueError):listing.plan(spec,data.__getitem__)
        data=dict(self.data);spec=copy.deepcopy(self.spec);index=json.loads(data[listing.INDEX])
        ref=index['shards'][-1];shard=json.loads(data[ref['workspace_path']]);shard['tasks'][-1]=shard['tasks'][0]
        data[ref['workspace_path']]=encoded(shard);index['shards'][-1]=listing.record(ref['workspace_path'],data[ref['workspace_path']])
        replace_index(data,spec,index)
        with self.assertRaises(ValueError):listing.plan(spec,data.__getitem__)

    def test_control_must_select_global_maximum_whole_batch(self):
        data=dict(self.data);spec=copy.deepcopy(self.spec);control=json.loads(data[listing.CONTROL])
        control['controlled_condition_id']=self.names[0];replace_control(data,spec,control)
        with self.assertRaises(ValueError):listing.plan(spec,data.__getitem__)

    def test_partial_parent_uncertainty_is_not_promoted_to_full_numeric(self):
        data=dict(self.data);spec=copy.deepcopy(self.spec);index=json.loads(data[listing.INDEX])
        index['accounted_parent_catalog']['p6_full_numeric_completion']=True;replace_index(data,spec,index)
        with self.assertRaises(ValueError):listing.plan(spec,data.__getitem__)

    def test_missing_extra_or_old_cold_only_linked_cases_never_pass(self):
        altered=self.text.replace('  '+self.selected['scientific_ids'][-1].split('.')[1]+'\n','')
        for text in (altered,self.text+'ForeignSuite.\n  Unexpected\n','OldColdSuite.\n  OnlyCold\n'):
            with self.subTest(),self.assertRaises(ValueError):listing.audit(text,self.selected)

    def test_large_bound_inventory_has_explicit_limit_while_default_stays_bounded(self):
        value=dict(metadata='x'*(9*1024**2))
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'inventory.json'
            with self.assertRaises(AssertionError):extension.save(path,value)
            self.assertFalse(path.exists())
            extension.save(path,value,maximum=32*1024**2)
            self.assertGreater(path.stat().st_size,8*1024**2)
