"""Declare trained-to-passive transitions, full raw replay and diagnostic negative control."""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols'
MANAGED='Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp'

def record(path):
    payload=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(payload),'canonical_lf_sha256':hashlib.sha256(payload).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--version',type=int,choices=(1,2,3),default=3)
    version=parser.parse_args().version
    inherited_path=f'{BASE}/P6-network-archive-v{4 if version==3 else 2}.json';inherited=json.loads((ROOT/inherited_path).read_bytes())
    source=(ROOT/MANAGED).read_text(encoding='utf-8');ids=list(inherited['expected_test_ids']);new_cases=[]
    for suite,count in (('AxoneManagedTrainingCheck',8),('AxoneLearnedReadoutCheck',3)):
        found=[suite+'.'+name for name in re.findall(r'TEST_F\('+suite+r',\s*(\w+)\)',source)]
        if len(found)!=count:raise ValueError('learned transition inventory changed: '+suite)
        ids+=found
        if suite=='AxoneLearnedReadoutCheck':new_cases=found
    if len(ids)!=58 or len(set(ids))!=58:raise ValueError('learned readout inventory is not unique')
    paths=sorted({MANAGED,'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        *[r['workspace_path'] for r in inherited['source_records']],
        *('Libraries/Nmsdk-PulseLib/Core/'+name for name in ('NNeuronAxoneTimeLearner.h','NNeuronAxoneTimeLearner.cpp',
            'TimeLearner/AxoneManagedTraining.h','TimeLearner/AxoneManagedTraining.cpp',
            'TimeLearner/FinalVerification.cpp','TimeLearner/ProbeEvidenceJson.cpp'))})
    value={'kind':'axone_learned_readout_contract','schema_version':1,'protocol_id':f'P6-learned-readout-v{version}',
        'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,
        'source_records':[record(path) for path in paths],'new_transition_cases':3,'managed_regressions':8,'archive_regressions':47,
        'inherited_inventory_only':{'workspace_path':inherited_path,'sha256':hashlib.sha256((ROOT/inherited_path).read_bytes()).hexdigest()},
        'cases':new_cases,
        'training':{'source_class':'NPulseGeneratorTransit','dataset_class':'NDatasetMatrix','frequency_hz':2000,
            'source_isi_s':[.01,.08],'source_amplitude':1.,'pulse_width_s':.001,'end_tick':600,'samples':601,
            'controller_version':2,'path_count':2,'private_initial_delay_s':.002,'maximum_delay_s':.6,
            'receiver_capacity_f':1e-9,'axon_node_capacity_f':1e-9,'axon_lt_time_constant_s':.00144,
            'receiver_threshold':1.,'receiver_feedback_gain':2.,'synapses_per_bank':1,'synaptic_resistance_ohm':86e6,
            'normalization':'synapse_count','maximum_synapses':128,'ordinary_budget':32,'negative_budget':4,
            'amplitude_absolute_tolerance':.001,'amplitude_relative_tolerance':0.,'ordinary_sync_tolerance_s':.001,
            'negative_sync_tolerance_s':.0001,'whole_packet_on_every_path':True,
            'scope':'The earlier sparse engineering M=2 model; does not establish the main M=4 carrier or classification.'},
        'transition':{'before':'Complete managed attempt and actual IsTrained checked before cancellation.',
            'record':'Exact training-report file bytes are SHA256-bound to the external archive lineage.',
            'detach':'Cancel the controller, delete only Trainer, initialize and explicitly reset the remaining network.',
            'invariants':'Actual source/tree/receiver objects retained; complete source/tree/receiver semantic identity changes only by removing Trainer from root_order.',
            'after':'Exactly DatasetMatrix, Axon, Neuron; full initial/final typed identities are saved.',
            'training_attested':False,'dynamic_checkpoint':False,'restored_certificate':False,
            'negative':'BudgetExhausted is archived and read diagnostically; it never becomes completed training.'},
        'readout':{'frequency_hz':2000,'end_tick':600,'samples':601,'frozen_tree_and_receiver':True,
            'patterns':{'target':[.01,.08],'prefix':[.01],'novel_packet':[.01,.04,.08]},
            'same_storage':'Target CSV matches every byte of the last fresh training verification and the reimported target CSV.',
            'source_length':'A one-event prefix and a three-event packet feed the same complete stream to both fixed learned paths without training-wave assignment.',
            'terminal_outcomes':'Missing, additional and right-censored terminal/receiver events remain recorded physical outcomes; no complete-output count is required for passive replay.',
            'fresh_process':'The three-event packet is included in a separate passive evaluation archive; learned tree/receiver hashes remain fixed.',
            'fresh_child_filter':'AxoneNetworkArchiveProcess.FreshImport','fresh_child_wall_seconds':120,
            'classification_evaluated':False,'threshold_calibrated':False},
        'capture':{'directory':'AxoneManagedTraining/<new fixture>',
            'training':'All complete probe*.csv/probe*.json and attempt.json.',
            'transition':'transition.json, original passive archive, full source/trainer-inclusive and passive physical identities.',
            'evaluation':'Complete 601-row readout CSV/JSON; source events, every terminal, all somas, LT input and actual receiver output.',
            'repeat':'Same-storage byte hashes or separate child package/expected/actual CSV, private-image absence checks and process log.'},
        'maximum_wall_seconds':7200,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':512*1024**2,
        'native_execution_performed':False,'scientific_result':None,
        'limitations':['No classifier or threshold calibration is performed; silence is raw data, not success or failure at recognition.',
            'External training lineage is not a restored IsTrained state or portable training attestation.',
            'This single-receiver reset protocol does not close continuous P7, sharing P8, primary P4 comparison or clean-source final replay.',
            'Three new checks require server compilation, native execution, independent raw/lineage audit and actual figure QA.']}
    target=ROOT/f'{BASE}/P6-learned-readout-v{version}.json';payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:raise FileExistsError('publish a new learned readout version')
    target.write_bytes(payload);print(json.dumps({'source_native_cases':58,'model_execution_performed':False}))

if __name__=='__main__':main()
