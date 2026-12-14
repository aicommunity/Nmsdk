"""Declare native profile inheritance checks before connected structural learning."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneNodeStorageProfile.cpp'

def record(path):
    payload=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(payload),'canonical_lf_sha256':hashlib.sha256(payload).hexdigest()}

def main():
    source=(ROOT/CPP).read_text(encoding='utf-8')
    ids=['AxoneNodeStorageProfileCheck.'+name for name in re.findall(r'TEST_F\(AxoneNodeStorageProfileCheck,\s*(\w+)\)',source)]
    if len(ids)!=2:raise ValueError('uniform image test inventory changed')
    ids.extend('P2UniformAxoneNodes/AxoneNodeProfileGrowth.PreservesDirectOverlayPhysicsAndInheritsProfileDuringGrowth/'+name for name in ('chain','chain_delay'))
    sources=[CPP,'Tests/Integration/Libraries/CMakeLists.txt','Tests/Integration/Libraries/AxoneHistoricalTargets.inc',
             *('Libraries/Nmsdk-PulseLib/Core/'+name for name in ('TimeLearner/AxoneNodeStorageProfile.h','TimeLearner/AxoneNodeStorageProfile.cpp',
                'NAxoneSegment.cpp','NAxoneChain.cpp','NAxoneChainAndDelay.cpp')),
             f'{BASE}/P1/recovery-alternative-profile-v1.json',f'{BASE}/P2/historical-patterns/span25ms.json']
    value={'kind':'axone_uniform_node_profile_contract','schema_version':1,'protocol_id':'P2-uniform-node-profile-v1',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,'source_records':[record(p) for p in sources],
           'profile':{'frequency_hz':20000,'capacity_f':25e-12,'lt_time_constant_s':.00144,'threshold':.02,'threshold_off':0.,
                      'pulse_amplitude':1.,'integrate':True,'stabilize_spike':True,
                      'base_membrane':'NPMembraneBio','base_lt_zone':'NPLTZone',
                      'nonfactors':'Complete native channel copies and original membrane/synapse parameters; no generic recipe defaults.'},
           'cases':[{'id':name,'carrier':carrier,'initial_nodes':3,'grown_nodes':7,'internode_delay_s':.002,
                     'source_recipe':f'{BASE}/P2/historical-patterns/span25ms.json','source_class':'NPulseGeneratorTransit',
                     'window_end_tick':5000,'samples_per_window':5001,'source_amplitude':1.,'source_width_s':.001,
                     'before':'Compare complete typed model after renaming only explicitly declared derived class labels, and compare every raw output sample with direct capacity overlay.',
                     'after':'Check inherited capacities/LT physics and retained old objects; capture all nodes and event counts without requiring a positive N=7 conduction outcome.'}
                    for name,carrier in (('chain','NAxoneChain'),('chain_delay','NAxoneChainAndDelay'))],
           'checks':['Base image descriptors unchanged; identical registration idempotent; different recipe at identical names rejected.',
                     'Invalid recipe rejected before publishing images or mutating the network.',
                     'Both carrier models preserve their original nonfactor physics and complete raw baseline waveforms.',
                     'New nodes inherit registered images after quiescent growth; native operation and clock checks remain active.'],
           'capture_directory':'AxoneNodeStorageProfile','maximum_wall_seconds':3600,'maximum_memory_bytes':2*1024**3,
           'maximum_expected_primary_bytes':64*1024**2,'native_execution_performed':False,'scientific_result':None,
           'training':False,'connected_receiver_edit':False,
           'limitations':['Source-prepared engineering step; requires fresh server compilation and native execution.',
                          'No connected tree transaction, parameter-lease handoff, delay learning, classification or complete structural acceptance.',
                          'Growth may change packet shape or lose events; every actual output remains recorded.',
                          'Registration is immutable but not an atomic rollback of the class namespace.']}
    path=ROOT/f'{BASE}/protocols/P2-uniform-node-profile-v1.json';payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if path.exists() and path.read_bytes()!=payload:raise FileExistsError('publish a new profile contract version')
    path.write_bytes(payload);print(json.dumps({'source_native_cases':len(ids),'model_execution_performed':False}))

if __name__=='__main__':main()
