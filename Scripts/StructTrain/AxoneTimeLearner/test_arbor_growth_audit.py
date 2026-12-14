"""Data-only guards; unit tables are never presented as native neuron results."""
from copy import deepcopy
import math
import unittest
import arbor_growth_audit as audit
from test_arbor_transfer_audit import unit_trace,changed

def rows():
    return [{'id':name,'purpose':purpose,'receiver_count':n,'samples':30001,
        'traces':[{'id':f'r{i}'} for i in range(1,n+1)]} for name,purpose,n in audit.schedule()]

def semantic_table():
    # Minimal metadata for path/port normalization, without XML or a simulator.
    node={'path':'$.Unit','class':'unit_metadata_only','frequency_hz':'20000','child_order':[],'aliases':[],
        'parameters':{'x':{'binding':False,'data':{'type':'binary64','value':'3ff0000000000000'}}}}
    return {'graph':{'identity':{'model':{'schema_version':1,'nodes':[node],
        'bindings':[{'target':'$.Unit:Input','source':'$.Other:Output','slot':'0','kind':'property_pointer'}],
        'caches':[{'path':'$.Unit','cached_channels':[],'cached_membranes':[]}]}}}}

class ArborGrowthAuditTests(unittest.TestCase):
    def test_source_configuration_cannot_be_analyzed_as_executed(self):
        with self.assertRaisesRegex(ValueError,'bound_runtime_required'):
            audit.runtime_schema({'kind':'axone_trained_arbor_growth_source','runtime_execution_allowed':False,'id':'span25_uniform_managed'})
    def test_true_flag_does_not_create_actual_parent_bindings(self):
        with self.assertRaisesRegex(ValueError,'ten_actual_parent_bindings_required'):
            audit.runtime_schema({'kind':'axone_trained_arbor_growth_condition','runtime_execution_allowed':True,'id':'span25_uniform_managed'})
    def test_complete_ordered_inventory_has_36_windows_and_287_recipient_records(self):
        value=rows();audit.index(value);self.assertEqual(sum(r['receiver_count'] for r in value),287)
    def test_one_missing_intermediate_window_is_rejected(self):
        value=rows();value.pop(7)
        with self.assertRaisesRegex(ValueError,'whole_window_inventory'):audit.index(value)
    def test_wrong_receiver_count_is_rejected(self):
        value=rows();value[3]['receiver_count']=1
        with self.assertRaisesRegex(ValueError,'ordered_window_inventory'):audit.index(value)
    def test_duplicate_recipient_identity_is_rejected(self):
        value=rows();value[-1]['traces'][-1]['id']='r1'
        with self.assertRaisesRegex(ValueError,'ordered_receiver_inventory'):audit.index(value)
    def test_reordered_complete_windows_are_rejected(self):
        value=rows();value[0],value[1]=value[1],value[0]
        with self.assertRaisesRegex(ValueError,'ordered_window_inventory'):audit.index(value)
    def test_new_recipient_is_allowed_without_assuming_its_old_isolated_waveform(self):
        audit.retained_traces([b'unit old recipient'],[b'unit old recipient',b'unit new recipient'],True)
    def test_one_ulp_change_of_an_old_terminal_is_rejected(self):
        raw=unit_trace();other=changed(raw,20,3,math.nextafter(0.,math.inf))
        with self.assertRaisesRegex(ValueError,'old_receiver_waveform_changed'):audit.retained_traces([raw],[other],False)
    def test_rollback_cannot_leave_an_extra_recipient(self):
        with self.assertRaisesRegex(ValueError,'old_receiver_waveform_changed'):audit.retained_traces([b'unit'],[b'unit',b'extra'],False)
    def test_private_replay_must_preserve_bytes(self):
        raw=unit_trace()
        with self.assertRaisesRegex(ValueError,'old_receiver_waveform_changed'):audit.retained_traces([raw],[raw+b'\n'],False)
    def test_subtree_reconstructs_boundary_kind_and_port_role(self):
        value=audit.subtree(semantic_table(),'$.Unit',{'$.Other:Output':'path1'})
        self.assertEqual(value['schema_version'],2);self.assertEqual(value['nodes'][0]['path'],'$')
        self.assertEqual(value['bindings'],[{'target':'$:Input','source':'path1','slot':'0','kind':'stimulus_port'}])
        self.assertEqual(value['stimulus_ports'],[{'id':'path1','type':'matrix_binary64'}])
    def test_unknown_external_binding_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'undeclared_subtree_boundary'):audit.subtree(semantic_table(),'$.Unit')
    def test_unused_boundary_port_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'unused_or_duplicate_subtree_port'):
            audit.subtree(semantic_table(),'$.Unit',{'$.Other:Output':'path1','$.Unused:Output':'path2'})
    def test_changed_parameter_cannot_disappear_in_subtree_projection(self):
        value=semantic_table();other=deepcopy(value);other['graph']['identity']['model']['nodes'][0]['parameters']['x']['data']['value']='4000000000000000'
        self.assertNotEqual(audit.subtree(value,'$.Unit',omit_root_input=True),audit.subtree(other,'$.Unit',omit_root_input=True))
    def test_cache_pointer_outside_the_component_is_rejected(self):
        value=semantic_table();value['graph']['identity']['model']['caches'][0]['cached_channels']=['$.Other']
        with self.assertRaisesRegex(ValueError,'subtree_external_reference'):audit.subtree(value,'$.Unit',omit_root_input=True)

if __name__=='__main__':unittest.main()
