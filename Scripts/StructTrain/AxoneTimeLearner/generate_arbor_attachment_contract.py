"""Declare unaccepted arbor attachment sources; never permit model execution."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
OUTPUT=BASE+'/P8/arbor-attachment-v1'
DESTINATION=BASE+'/protocols/P8-arbor-attachment-source-v1.json'
GENERATOR='Scripts/StructTrain/AxoneTimeLearner/generate_source_binding_integration_contract.py'
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
CASES={
    'MeasuresActualOldPacketBeforeAndAfterAppendingPrivateLeaves':(2,2,'NAxoneChainAndDelay'),
    'AppendsUnmyelinatedSectionsWithExplicitProfiles':(2,2,'NAxoneChain'),
    'AddsAnotherGroupWithoutReservingTheFinalReceiverCount':(2,3,'NAxoneChainAndDelay'),
    'ActiveTerminalDelayLeaseBlocksStructuralChanges':(2,0,'NAxoneChainAndDelay'),
    'RejectsGrowthOfAnOldSectionBeforeMutation':(0,0,'NAxoneChainAndDelay'),
    'RejectsRebindingOfAnExistingPortBeforeMutation':(0,0,'NAxoneChainAndDelay'),
    'RejectsMissingProfilesAndDeclaredResourceLimits':(0,0,'NAxoneChainAndDelay'),
    'ParticipantRefusalRestoresTheOldPhysicalPacketAndRevokesAuthority':(3,2,'NAxoneChainAndDelay'),
    'ParticipantExceptionRestoresConnectionsAndActualSamples':(3,2,'NAxoneChainAndDelay'),
    'RejectsReentrantCalculationAndNewControllerDuringApproval':(2,0,'NAxoneChainAndDelay'),
    'FailedRollbackBlocksCalculationUntilExplicitFactoryReset':(4,0,'NAxoneChainAndDelay'),
    'ForeignOldTerminalListenerLeavesTheFailureExplicit':(4,0,'NAxoneChainAndDelay'),
}


def dependency():
    spec=importlib.util.spec_from_file_location('attachment_joint_inputs',ROOT/GENERATOR)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def source_paths():
    return list(dict.fromkeys(dependency().source_paths()+[
        'Scripts/StructTrain/AxoneTimeLearner/generate_arbor_attachment_contract.py',
        'Libraries/Nmsdk-PulseLib/CMakeLists.txt',
        'Libraries/Nmsdk-PulseLib/Core/NAxoneTreeChain.h',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneTreeAttachment.h',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneTreeAttachment.cpp']))


def write_new_or_equal(path,value):
    raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if path.exists() and path.read_bytes()!=raw:raise FileExistsError('publish a new attachment source version')
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    return {'workspace_path':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def main():
    module=dependency();old=module.test_ids()
    found=re.findall(r'TEST_F\(AxoneTreeAttachmentCheck,\s*(\w+)\)',(ROOT/TEST).read_text(encoding='utf-8'))
    if set(found)!=set(CASES) or len(found)!=12:raise ValueError('attachment_case_inventory_changed')
    ids=old+['AxoneTreeAttachmentCheck.'+name for name in found]
    if len(ids)!=119 or len(set(ids))!=119:raise ValueError('joint_attachment_inventory_changed')
    records=[]
    for path in source_paths():
        raw=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':path,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    conditions=[]
    for index,name in enumerate(found):
        status,windows,carrier=CASES[name]
        case={'kind':'axone_arbor_attachment_case','schema_version':1,'id':name,'gtest_filter':'AxoneTreeAttachmentCheck.'+name,
            'model_execution_allowed':False,'native_execution_performed':False,
            'source':{'dataset':'NDatasetMatrix','generator':'NPulseGeneratorTransit','M':2,'isi_s':[.01,.08],
                'frequency_hz':2000,'expected_source_ticks':[20,180],'pulse_width_s':.001,'amplitude':1,
                'ordinal_pulse_routing':False},
            'base_tree':{'stem':{'id':'Stem','carrier':'NAxoneChain','nodes':1},'private_sections':['First','Last'],
                'private_carrier':'NAxoneChainAndDelay','nodes_per_private_section':3,'internode_delay_s':.002,
                'ports':{'first':'First','last':'Last'},'primary_port':'last'},
            'receiver':{'class_recipe':'AxoneNativeProbe_'+name,'parent':'NSPNeuronGen','soma_parts':2,
                'dendrite_lengths':[1,1],'synapses_per_bank':1,'resistance_ohm':86e6,'capacity_f':1e-9,
                'threshold':1,'feedback_gain':2},
            'proposal':{'new_sections':['B1','B2'],'parent':'Stem','attach_segment':1,'carrier':carrier,
                'nodes_per_section':3,'internode_delay_s':.002 if carrier=='NAxoneChainAndDelay' else None,
                'profile':{'membrane_class':'NPMembraneBio','ltzone_class':'AxoneNativeStable_'+name,
                    'positive_generator_class':'NPNeuronPosCGenerator'},
                'maximum_new_sections':16,'maximum_new_nodes':16,'maximum_new_fifo_samples':1024},
            'expected_primary_status':status,'full_source_windows':windows,'samples_per_window':601,
            'standalone_tree_calculations':1 if name=='FailedRollbackBlocksCalculationUntilExplicitFactoryReset' else 0,
            'scope':'Arbor structure/authority engineering. New B/C groups are prospective receiver arbors; no additional receiver neuron or training is claimed.'}
        if name=='AddsAnotherGroupWithoutReservingTheFinalReceiverCount':case['proposal']['second_group']=['C1','C2']
        conditions.append(write_new_or_equal(ROOT/OUTPUT/f'{index+1:02d}-{name}.json',case))
    write_new_or_equal(ROOT/OUTPUT/'conditions.json',{'kind':'axone_arbor_attachment_case_inventory','schema_version':1,
        'model_execution_allowed':False,'cases':conditions,'source_windows':11,'source_samples':6611,'standalone_tree_calculations':1})
    value={'kind':'axone_arbor_attachment_source_declaration','schema_version':1,'protocol_id':'P8-arbor-attachment-source-v1',
        'status':'source_prepared_unaccepted','model_execution_allowed':False,'native_execution_performed':False,
        'expected_test_ids':ids,'source_records':records,'new_case_configs':conditions,
        'physical_scope':{'full_source_windows':11,'source_samples':6611,'standalone_tree_calculations':1,
            'old_response_after_success':'measure and retain equality or difference; do not force a favourable physical result',
            'old_response_after_verified_rollback':'all fresh-reset analogue CSV bytes must match'},
        'required_before_model_execution':['successful joint source/binding native acceptance',
            'independent attachment auditor and declared negative controls',
            'new runnable protocol with bound prerequisite lineage',
            'clean server build, smoke, process closure and runtime capture'],
        'limitations':['This source declaration is intentionally unsupported by Run-Server15NativeGate.',
            'No new receiver-neuron attachment, shared-clock coordinator, dependency certificate or complete P8.',
            'Native Build resets tree dynamics; continuous spike traffic is not a preserved checkpoint.']}
    record=write_new_or_equal(ROOT/DESTINATION,value)
    print(json.dumps({'source_native_cases':len(ids),'new_cases':12,'source_files':len(records),'condition_files':len(conditions)+1,
        'protocol_sha256':record['sha256'],'models_executed':False}))


if __name__=='__main__':main()
