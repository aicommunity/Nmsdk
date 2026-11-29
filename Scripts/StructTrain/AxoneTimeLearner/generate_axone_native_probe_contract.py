"""Declare physical external-graph observation checks; generate source inputs only."""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
SOURCES=(CPP,*(f'Libraries/Nmsdk-PulseLib/Core/TimeLearner/{name}' for name in
    ('AxoneNativeProbe.h','AxoneNativeProbe.cpp','ProbeObservation.cpp','FinalVerification.cpp','ModelIdentity.cpp','NativeModelEditor.cpp')))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--overwrite',action='store_true');parser.add_argument('--version',type=int,choices=(1,2,3,4),default=4);args=parser.parse_args()
    destination=ROOT/f'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-external-probe-v{args.version}.json'
    records=[];ids=[]
    for source in SOURCES:
        data=(ROOT/source).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':source,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()})
        if source==CPP:ids=['AxoneNativeProbeCheck.'+name for name in re.findall(r'TEST_F\(AxoneNativeProbeCheck,\s*(\w+)\)',data.decode('utf-8'))]
    if len(ids)!=10 or len(set(ids))!=10:raise ValueError('external_probe_inventory_changed')
    value={'kind':'axone_external_probe_contract','schema_version':1,'protocol_id':f'P2-external-probe-v{args.version}',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,'source_records':records,
           'frequency_hz':2000,'source_isi_s':[.01,.08],'source_onset_ticks':[20,180],
           'source':{'dataset':'NDatasetMatrix','generator':'NPulseGeneratorTransit','amplitude':1,'pulse_width_s':.001,
                     'state_generation':2,'delay_s':2,'loop':False,'advance_sample_after_burst':False,'transit':False,'pattern_output':False,'frequency_deviation':0},
           'tree':{'component':'NAxoneTreeChain','stem':{'carrier':'NAxoneChain','nodes':1},
                   'terminals':{'carrier':'NAxoneChainAndDelay','count':2,'nodes_each':3,'internode_delay_s':.002},
                   'node_lt_profile':{'threshold':.02,'threshold_off':0,'integrated':True,'stabilized':True,'time_constant_s':.00144,'pulse_amplitude':1},
                   'routing':'A single generator feeds the stem. Each private terminal transmits the complete source packet.'},
           'receiver':{'base_image':'NSPNeuronGen','soma_parts':2,'dendrite_lengths':[1,1],'synapses_each':1,'resistance_ohm':86e6,
                       'capacity_exc_f':1e-9,'capacity_inh_f':1e-9,'feedback_gain':2,'threshold':1,
                       'threshold_purpose':'explicit subthreshold engineering characterization'},
           'capture':{'window_s':.3,'samples_per_complete_trial':601,'columns':['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output'],
                      'reset':'Full coordinator-owned root reset at time zero before each trial.',
                      'evidence':'Full shared ProbeObservation codec, prepared context, model identity, integration bounds and actual source/terminal events.',
                      'file_names':'probe<sequence> per fixture; actual run/trial identities remain inside evidence and are never filesystem paths.'},
           'measured_verification':{'schema':3,'routing':'axone_full_burst','wave_assignment':'ordered_whole_burst','peak_selection':'assigned_burst_wave',
                                    'fixed_reference':'last path','minimum_amplitude':1e-6,
                                    'fresh_check_expected':'outside_tolerance with diagnostic certificate exact=false on the deliberately unedited, unsynchronized graph',
                                    'amplitude_absolute_tolerance':1e-5,'sync_tolerance_s':.0001},
           'additional_channel_bound_inspection':{'frequency_hz':20000,'capacities_f':[1e-9,2.5e-11],
                                                  'model_calculated':False,'scope':'Two-bank fixture with the shared actual-equation admission; not a replay or global stability proof for the four-bank pilot.'},
           'maximum_wall_seconds':1800,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':128*1024**2,
           'native_execution_performed':False,'training_performed':False,'scientific_result':None,
           'claim_scope':'Physical read-only packet/somatic observation and rejection boundaries. Shared captured references and fresh verification must reject unsynchronized selected responses.',
           'limitations':['Direct generator-to-tree input only; grafted stems require a subsequent adapter version.',
                          'No hidden routing, per-event splitter, neuron source, coefficient search, normalization or root Calculate inside the observer.',
                          'Incomplete or ambiguous measured soma waves are not replaced by predicted arrivals or a global maximum.',
                          'Channel coefficient admission is not global nonlinear stability or a causal explanation of feedback excursions.',
                          'No learned classifier, IsTrained transition, full network checkpoint, local physical learning or P2 acceptance.']}
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    if destination.exists() and destination.read_bytes()!=payload and not args.overwrite:raise FileExistsError('publish a new contract version')
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(payload)
    print(json.dumps({'source_native_cases':len(ids),'model_execution_performed':False}))

if __name__=='__main__':main()
