"""Publish source inputs for managed axonal sessions and their physical regressions."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
SUITES={
    'AxoneManagedTrainingCheck':('Test_PulseLib_AxoneManagedTraining.cpp',8),
    'AxoneTimeLearner':('Test_PulseLib_AxoneTimeLearner.cpp',8),
    'AxoneReceiverEdit':('Test_PulseLib_AxoneReceiverEdit.cpp',8),
    'AxoneNativeProbeCheck':('Test_PulseLib_AxoneNativeProbe.cpp',10),
}
CORE=['NNeuronAxoneTimeLearner.h','NNeuronAxoneTimeLearner.cpp',
      *('TimeLearner/'+name for name in (
          'AxoneManagedTraining.h','AxoneManagedTraining.cpp','AxoneNativeProbe.h','AxoneNativeProbe.cpp',
          'AxoneReceiverEdit.h','AxoneReceiverEdit.cpp','ProbeObservation.cpp','FinalVerification.cpp',
          'MeasuredSynapseCountSearch.cpp','MeasuredResistanceSearch.cpp'))]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--overwrite',action='store_true')
    parser.add_argument('--version',type=int,choices=(1,2,3),default=3)
    args=parser.parse_args();records=[];ids=[]
    sources=[*(f'Tests/Integration/Libraries/{file}' for file,_ in SUITES.values()),
             *('Libraries/Nmsdk-PulseLib/Core/'+name for name in CORE)]
    for path in sources:
        payload=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':path,'canonical_lf_bytes':len(payload),
                        'canonical_lf_sha256':hashlib.sha256(payload).hexdigest()})
        for suite,(file,count) in SUITES.items():
            if path.endswith('/'+file):
                found=[suite+'.'+name for name in re.findall(r'TEST_F\('+suite+r',\s*(\w+)\)',payload.decode())]
                if len(found)!=count:raise ValueError('declared_test_inventory_changed: '+suite)
                ids.extend(found)
    if len(ids)!=34 or len(set(ids))!=34:raise ValueError('duplicate_managed_test_identity')
    value={'kind':'axone_managed_training_contract','schema_version':1,'protocol_id':f'P2-managed-training-v{args.version}',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents',
           'expected_test_ids':ids,'source_records':records,
           'new_managed_cases':8,'regression_cases':26,
           'engineering_fixture':{'source_class':'NPulseGeneratorTransit','dataset_class':'NDatasetMatrix',
              'isi_s':[.01,.08],'source_ticks':[20,180],'source_amplitude':1,'pulse_width_s':.001,
              'frequency_hz':2000,'window_end_tick':600,'samples_per_trial':601,
              'tree':'One NAxoneChain stem node; two private NAxoneChainAndDelay leaves, three nodes each; every path receives the complete packet.',
              'initial_internode_delay_s':.002,'editable_internode':1,'maximum_delay_s':.6,
              'node_lt_time_constant_s':.00144,'node_channel_capacity_f':1e-9,
              'receiver_channel_capacity_f':1e-9,'receiver_threshold':1,'feedback_gain':2,
              'receiver_banks':['Dendrite1_1','Dendrite2_1'],'initial_synapses':[1,1],
              'initial_resistance_ohm':[86e6,86e6],'normalization_modes':['synapse_count','tip_resistance'],
              'maximum_synapses':128,'resistance_bounds_ohm':[8.6e6,860e6],
              'ordinary_attempt_budget':32,'minimum_budget':4,'resistance_budget':16,
              'ordinary_amplitude_absolute_tolerance':.001,'ordinary_sync_tolerance_s':.001,
              'minimum_budget_sync_tolerance_s':.0001,'resistance_amplitude_absolute_tolerance':0,
              'already_aligned_initial_first_delay_s':.082,
              'scope':'M=2 subthreshold engineering only. An already aligned graph tests fresh certification without claiming learning.'},
           'search':{'routing':'axone_full_burst','wave_assignment':'ordered_whole_burst','peak_selection':'assigned_burst_wave',
              'references':'One separate complete-packet presentation per input before edits; own initial raw selected amplitude is fixed.',
              'candidate':'Fresh reference-path presentation followed by a separate selected-input presentation at the same revision.',
              'delay':'Measured relative peak error proposes an integer private internode delay; nearest unvisited ticks handle repeats and clipping.',
              'amplitude':'Timing first; measured Ns secant with integer mesh, or measured log(Rs) refinement with a declared 17-point log mesh.',
              'acceptance':'Every candidate is measured. Only a complete fresh FinalVerificationSession Exact certificate at the current physical identity sets IsTrained.',
              'budget':'All requested, actually emitted and completed presentations are counted; final all-input pass is reserved inside the total budget.',
              'fairness':'One candidate per nonfixed path per round; all paths retain the complete packet; final path delay and bank remain fixed.'},
           'capture':{'directory':'AxoneManagedTraining','per_trial':['native evidence JSON','601-row raw CSV'],
              'attempt':'attempt.json with source protocol, complete trial and parameter journal and final diagnostic certificate when available',
              'columns':['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output']},
           'maximum_wall_seconds':3600,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':256*1024**2,
           'native_execution_performed':False,'scientific_result':None,
           'claim_scope':'Eight new engineering checks plus 26 physical/legacy regressions. Honest negative search outcomes remain valid scientific outcomes, while invalid observations fail the implementation checks.',
           'limitations':['No full P2 acceptance, classification, local training, main M=4 study or final carrier choice.',
                          'This sparse engineering packet uses the earlier 1 nF node profile, independently of the 25 pF P1 confirmation.',
                          'No whole-network portable training proof is issued. Channel integration admission does not establish global nonlinear stability.']}
    destination=ROOT/f'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-managed-training-v{args.version}.json'
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if destination.exists() and destination.read_bytes()!=payload and not args.overwrite:raise FileExistsError('publish a new version')
    destination.write_bytes(payload)
    print(json.dumps({'source_native_cases':len(ids),'model_execution_performed':False}))

if __name__=='__main__':main()
