"""Publish passive-readout engineering inputs and existing training-probe regressions."""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'

def record(path):
    value=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(value),'canonical_lf_sha256':hashlib.sha256(value).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',type=int,choices=(2,),default=2)
    version=parser.parse_args().version
    source=(ROOT/CPP).read_text(encoding='utf-8')
    groups={name:re.findall(r'TEST_F\('+name+r',\s*(\w+)\)',source) for name in ('AxoneNativeProbeCheck','AxoneReadoutCheck')}
    if tuple(len(groups[name]) for name in groups)!=(10,7):
        raise ValueError('readout/regression case inventory changed')
    ids=[group+'.'+name for group,names in groups.items() for name in names]
    paths=[CPP,'Tests/Integration/Libraries/CMakeLists.txt',
           *('Libraries/Nmsdk-PulseLib/Core/'+name for name in (
               'TimeLearner/AxoneNativeReadout.h','TimeLearner/AxoneNativeReadout.cpp',
               'TimeLearner/AxoneNativeProbe.h','TimeLearner/AxoneNativeProbe.cpp',
               'TimeLearner/ModelIdentity.cpp','TimeLearner/NativeModelBuilder.cpp','TimeLearner/StorageProfiles.cpp'))]
    value={'kind':'axone_native_readout_v2_contract','schema_version':1,'protocol_id':f'P6-native-readout-v{version}',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents',
           'expected_test_ids':ids,'source_records':[record(path) for path in paths],
           'readout_checks':7,'training_probe_regressions':10,
           'readout_fixture':{'frequency_hz':2000,'end_tick':600,'samples':601,
               'source_class':'NPulseGeneratorTransit','dataset_class':'NDatasetMatrix','source_isi_s':[.01,.04,.08],
               'source_amplitude':1.,'source_width_s':.001,'source_expected_ticks':[20,100,260],
               'whole_stream_to_all_paths':True,'paths':2,'short_receiver_lengths':[1,1],
               'receiver_capacity_f':1e-9,'receiver_threshold':1.,'silent_control_threshold':100.,
               'feedback_gain':2.,'synapses':[1,1],'resistance_ohm':[86e6,86e6],
               'stem_carrier':'NAxoneChain','stem_nodes':1,'private_carrier':'NAxoneChainAndDelay','private_nodes':3,
               'initial_internode_delay_s':.002,'axon_capacity_f':1e-9,'axon_lt_time_constant_s':.00144,
               'scope':'Sparse engineering fixture inherited from the accepted external probe; not the qualified C25 pF/20 kHz main M=4 carrier.'},
           'captures':{'directory':'AxoneNativeProbe','complete_cases':['three_source_two_paths','silent_receiver'],
               'raw_columns':['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output'],
               'invalid_cases':['pattern_mutation','axon_edit','missing_tick','unexpected_reset','partial_window','sink_failure'],
               'native_assertions_only':['frozen receiver changed before Begin','trial ID reuse','unchanged training-probe dimensional admission']},
           'maximum_wall_seconds':5400,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':64*1024**2,
           'native_execution_performed':False,'scientific_result':None,'training':False,'classification':False,
           'limitations':['Engineering admission only, no completed P6 independent recognition series.',
               'Readout v1 requires the three passive roots; archive lineage before removing the trainer.',
               'Finite complete observations may contain silent, lost, additional or censored responses.',
               'No frozen threshold calibration, model export, continuity protocol or coupled-receiver acceptance is supplied.']}
    target=ROOT/f'{BASE}/protocols/P6-native-readout-v{version}.json'
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:
        raise FileExistsError('publish a new native-readout contract version')
    target.write_bytes(payload)
    print(json.dumps({'source_native_cases':len(ids),'model_execution_performed':False}))

if __name__=='__main__':
    main()
