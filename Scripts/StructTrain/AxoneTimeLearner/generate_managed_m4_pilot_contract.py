"""Publish the bounded M=4 native pilot and its replay recipes; run no models."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneManagedPilot.cpp'
CORE='Libraries/Nmsdk-PulseLib/Core/'

def save(path,value):
    target=ROOT/path;payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:raise FileExistsError('publish a new pilot version: '+path)
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)

def record(path):
    data=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--version',type=int,choices=(1,2),default=2)
    version=parser.parse_args().version
    source=(ROOT/CPP).read_text(encoding='utf-8')
    checks=['AxoneManagedBuilderCheck.'+name for name in re.findall(r'TEST_F\(AxoneManagedBuilderCheck,\s*(\w+)\)',source)]
    if len(checks)!=2:raise ValueError('builder inventory changed')
    cases=[];paths=[]
    for span in (25,480):
        historical_path=f'{BASE}/P2/historical-patterns/span{span}ms.json'
        historical=json.loads((ROOT/historical_path).read_bytes())
        # The included C++ historical target and original recipe remain exact
        # replay inputs, including the first event latency, rather than a
        # normalized 0/80/240/480 shorthand.
        for capacity,label in ((1e-9,'1000pf'),(25e-12,'25pf')):
            case_id=f'span{span}_c{label}'
            case={'kind':'axone_managed_m4_pilot_case','schema_version':1,'id':case_id,
                  'expected_test_id':'P2ManagedM4/AxoneManagedPilot.CapturesDeclaredM4Attempt/'+case_id,
                  'historical_recipe':historical_path,'historical_recipe_record':record(historical_path),
                  'nominal_span_ms':span,'M':4,'frequency_hz':20000,'window_end_tick':30000,'samples_per_trial':30001,
                  'source':{'dataset_class':'NDatasetMatrix','generator_class':'NPulseGeneratorTransit','amplitude':1.,
                            'pulse_width_s':.001,'repeat_delay_s':2.,'state_generation':2,
                            'loop_samples':False,'advance_sample_after_burst':False,'input_policy':'whole_packet_on_every_path'},
                  'axon':{'tree_class':'NAxoneTreeChain','stem_carrier':'NAxoneChain','stem_nodes':1,
                          'private_carrier':'NAxoneChainAndDelay','private_leaves':4,'nodes_per_leaf':3,
                          'initial_internode_delay_s':.002,'editable_internode':1,'maximum_internode_delay_s':.6,
                          'node_capacity_f':25e-12,'node_lt_time_constant_s':.00144,'node_threshold':.02,
                          'node_threshold_off':0.,'node_pulse_amplitude':1.,'lt_integration':True,'spike_stabilizer':True,
                          'last_leaf_fixed':True},
                  'receiver':{'base_class':'NSPNeuronGen','structure_mode':2,'soma_parts':4,
                              'dendritic_lengths':[1,1,1,1],'channel_capacity_f':capacity,'feedback_gain':2.,
                              'initial_threshold':1.,'synapses':[1,1,1,1],'resistance_ohm':[86e6]*4},
                  'training':{'normalization':'synapse_count','maximum_synapses':128,'maximum_presentations':128,
                              'amplitude_absolute_tolerance':1e-5,'amplitude_relative_tolerance':0.,'sync_tolerance_s':.02,
                              'routing':'axone_full_burst','wave_assignment':'ordered_whole_burst','peak_selection':'assigned_burst_wave',
                              'amplitude_targets':'Own initial selected raw amplitudes, captured separately before edits; never a common imposed target.',
                              'fresh_final_pass':'One separate full-packet trial for every input, reserved within the same total budget.'},
                  'native_execution_performed':False,'scientific_result':None}
            path=f'{BASE}/P2/managed-m4-pilot-v{version}/{case_id}.json';save(path,case);cases.append(case);paths.extend((path,historical_path))
    sources=[CPP,'Tests/Integration/Libraries/CMakeLists.txt','Tests/Integration/Libraries/AxoneHistoricalTargets.inc',
             *(CORE+name for name in ('TimeLearner/AxoneNativeModelBuilder.h','TimeLearner/AxoneNativeModelBuilder.cpp',
                  'TimeLearner/AxoneManagedTraining.h','TimeLearner/AxoneManagedTraining.cpp',
                  'NNeuronAxoneTimeLearner.h','NNeuronAxoneTimeLearner.cpp','TimeLearner/AxoneNativeProbe.cpp',
                  'TimeLearner/StorageProfiles.cpp')), *dict.fromkeys(paths)]
    value={'kind':'axone_managed_m4_pilot_contract','schema_version':1,'protocol_id':f'P2-managed-m4-pilot-v{version}',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents',
           'expected_test_ids':checks+[c['expected_test_id'] for c in cases],'source_records':[record(p) for p in sources],
           'cases':cases,'builder_checks':2,'scientific_conditions':4,
           'question':'Can complete-packet M=4 somatic waves be assigned and trained with the qualified axonal carrier in both historical time scales and both receiving membrane profiles?',
           'capture':{'directory':'AxoneManagedPilot','per_trial':['full 30001-row CSV','full typed tree and receiver identities plus native measurement evidence'],
                      'attempt':'Complete search journal and an explicit physical-negative flag; fresh certificate only when actually obtained.',
                      'columns':['tick','time','source','path1','path2','path3','path4','soma1','soma2','soma3','soma4','lt_input','neuron_output']},
           'outcomes':{'scientific_negative':'Complete finite uniform-window recording with a valid source but packet loss or missing/ambiguous/clipped somatic wave assignments; preserve raw evidence and InvalidObservation.',
                       'search_negative':'OutsideTolerance or BudgetExhausted with actual final evidence; no forced success.',
                       'implementation_failure':'Incomplete/nonfinite samples, clock, source, identity, lifetime, operation-ledger or graph-construction failure; fails native acceptance.',
                       'native_pass':'Execution and data-integrity acceptance only; never implies successful learning in all four conditions.'},
           'maximum_wall_seconds':14400,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':2*1024**3,
           'native_execution_performed':False,'scientific_result':None,
           'limitations':['Bounded pilot, no classification or full P2/P3 acceptance.',
                          'At 20 kHz the carrier has a measured frequency-dependent lag; higher-clock refinement is a separate declared experiment.',
                          'A constant FIFO internode is a phenomenological axonal delay, not established anatomical myelination or a local biological learning rule.',
                          'Neither repeated deterministic sessions nor two different body capacities are independent random replications.',
                          'No normalization edit is claimed unless it occurs in the journal and is independently verified.']}
    save(f'{BASE}/protocols/P2-managed-m4-pilot-v{version}.json',value)
    print(json.dumps({'source_native_cases':6,'model_execution_performed':False}))

if __name__=='__main__':main()
