"""Metadata-only provenance guards; no fake native closure or trained model."""
from copy import deepcopy
import math
from pathlib import Path
import tempfile
import unittest
import arbor_growth_runtime as r
from main_execution_budget import guarded_selection,validate_limits

def pair_rows():return [{'id':i,'native_pointer':'unit-native-'+i,'analysis_pointer':'unit-reader-'+i} for i in r.design.transfer.ids()]

def inventory_fixture(folder):
    # Plain equal byte files exercise roles/paths, never a native-pointer JSON.
    for name in ('archive.root.json','component','native','analysis','cold','network','report','transfer','transfer-analysis','arbor','bundle','bundle-pointer'):
        (folder/name).write_bytes(b'unit file-inventory bytes only')
    p={'native_pointer':{'archive_relative':'native'},'analysis_pointer':{'archive_relative':'analysis'},
        'cold_analysis_pointer':{'archive_relative':'cold'},'archive':{'data_relative_path':'network'},'training_report':{'data_relative_path':'report'}}
    q={'native_pointer':{'archive_relative':'transfer'},'analysis_pointer':{'archive_relative':'transfer-analysis'},
        'arbor_archive':{'data_relative_path':'arbor'}}
    return {'span_ms':25,'component_admission':{'archive_relative':'component'},'training_bindings':{'unit_a':p,'unit_b':deepcopy(p)},
        'transfer_bindings':{'unit_a':q,'unit_b':deepcopy(q)},'parent_bundle':{'data_relative_path':'bundle','pointer':{'archive_relative':'bundle-pointer'}}}

class ArborGrowthRuntimeTests(unittest.TestCase):
    def test_exact_fifty_pair_inventory(self):self.assertEqual(len(r.complete_transfer_pairs(pair_rows())),50)
    def test_missing_transfer_cannot_be_filled_by_a_flag(self):
        with self.assertRaisesRegex(RuntimeError,'fifty_actual_transfer_pairs_required'):r.complete_transfer_pairs(pair_rows()[:-1])
    def test_duplicate_transfer_cannot_replace_another_outcome(self):
        value=pair_rows();value[-1]=deepcopy(value[0])
        with self.assertRaisesRegex(RuntimeError,'transfer_pair_inventory'):r.complete_transfer_pairs(value)
    def test_unknown_transfer_case_is_rejected(self):
        value=pair_rows();value[-1]['id']='unknown'
        with self.assertRaisesRegex(RuntimeError,'transfer_pair_inventory'):r.complete_transfer_pairs(value)
    def test_undeclared_pointer_role_is_rejected(self):
        value=pair_rows();value[0]['replacement_native']='unit'
        with self.assertRaisesRegex(RuntimeError,'transfer_pair_inventory'):r.complete_transfer_pairs(value)
    def test_source_configuration_cannot_enter_native_selection(self):
        recipe={'kind':'axone_trained_arbor_growth_contract','bound_condition_ids':['span25_uniform_managed']}
        c={'id':'span25_uniform_managed','kind':'axone_trained_arbor_growth_source','runtime_execution_allowed':False}
        with self.assertRaisesRegex(ValueError,'selection_mismatch'):guarded_selection(recipe,c,r.TEST_PREFIX+c['id'])
    def test_one_condition_cannot_select_another(self):
        recipe={'kind':'axone_trained_arbor_growth_contract','bound_condition_ids':['span25_uniform_managed']}
        c={'id':'span25_uniform_managed','kind':r.KIND,'runtime_execution_allowed':True}
        with self.assertRaisesRegex(ValueError,'selection_mismatch'):guarded_selection(recipe,c,r.TEST_PREFIX+'span50_uniform_managed')
    def test_unbound_case_is_rejected(self):
        c={'id':'span25_uniform_managed','kind':r.KIND,'runtime_execution_allowed':True}
        with self.assertRaisesRegex(ValueError,'not_bound_by_protocol'):
            guarded_selection({'kind':'axone_trained_arbor_growth_contract','bound_condition_ids':[]},c,r.TEST_PREFIX+c['id'])
    def test_limits_cover_every_window_and_recipient(self):
        value=r.limits();validate_limits(value)
        self.assertEqual((value['maximum_windows'],value['maximum_samples'],value['maximum_receiver_windows'],value['maximum_receiver_samples']),
            (36,1080036,287,8610287));self.assertEqual(value['maximum_primary_bytes'],8*r.GIB)
    def test_projection_preserves_the_published_input_values(self):
        source=Path(__file__).resolve().parents[3];c=r.h.read(source/(r.design.SOURCE+'span25_uniform_managed.json'))
        runtime=deepcopy(c);runtime.update(kind=r.KIND,runtime_execution_allowed=True,training_bindings={'unit':'schema'},transfer_bindings={'unit':'schema'})
        self.assertEqual(r.source_projection(runtime),c)
        runtime['source_isi_s'][0]=math.nextafter(runtime['source_isi_s'][0],math.inf)
        self.assertNotEqual(r.source_projection(runtime),c)
    def test_dependency_paths_are_deduplicated_but_roles_are_retained(self):
        with tempfile.TemporaryDirectory(prefix='axone-growth-role-unit-') as name:
            folder=Path(name).resolve();c=inventory_fixture(folder);values=r.dependencies(folder,c)
            self.assertEqual(len(values),10);entry=next(v for v in values if v['path']==str(folder/'network'))
            self.assertEqual(entry['roles'],['unit_a:training:archive','unit_b:training:archive'])
    def test_role_swap_is_rejected_even_for_equal_bytes(self):
        with tempfile.TemporaryDirectory(prefix='axone-growth-role-unit-') as name:
            folder=Path(name).resolve();c=inventory_fixture(folder)
            doc={'kind':'axone_trained_arbor_growth_parent_dependencies','schema_version':1,'span_ms':25,'dependencies':r.dependencies(folder,c)}
            r.check_dependency_document(doc,folder,c);doc['dependencies'][0]['roles']=['wrong']
            with self.assertRaisesRegex(RuntimeError,'role_or_dependency_changed'):r.check_dependency_document(doc,folder,c)
    def test_parent_artifact_path_swap_is_rejected_even_for_equal_bytes(self):
        with tempfile.TemporaryDirectory(prefix='axone-growth-role-unit-') as name:
            folder=Path(name).resolve();c=inventory_fixture(folder)
            doc={'kind':'axone_trained_arbor_growth_parent_dependencies','schema_version':1,'span_ms':25,'dependencies':r.dependencies(folder,c)}
            c['training_bindings']['unit_a']['archive']['data_relative_path']='report'
            with self.assertRaisesRegex(RuntimeError,'role_or_dependency_changed'):r.check_dependency_document(doc,folder,c)
    def test_four_bundle_inputs_leave_room_for_the_capacity_ticket(self):
        with tempfile.TemporaryDirectory(prefix='axone-growth-role-unit-') as name:
            folder=Path(name).resolve();c=inventory_fixture(folder);values=r.external_inputs(folder,c)
            self.assertEqual(len(values),4);self.assertEqual({v['name'] for v in values},
                {'archive_marker','component_admission','parent_dependency_bundle','parent_bundle_seal'})

if __name__=='__main__':unittest.main()
