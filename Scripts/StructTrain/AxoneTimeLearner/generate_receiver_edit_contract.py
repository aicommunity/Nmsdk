"""Declare external-port receiving-bank edits and rollback checks; generate source inputs only."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
CPP="Tests/Integration/Libraries/Test_PulseLib_AxoneReceiverEdit.cpp"
SOURCES=(CPP,*("Libraries/Nmsdk-PulseLib/Core/TimeLearner/"+name for name in
    ("AxoneReceiverEdit.h","AxoneReceiverEdit.cpp","ModelArchive.h","ModelArchive.cpp","NativeModelEditor.h","NativeModelEditor.cpp")))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--overwrite',action='store_true');parser.add_argument('--version',type=int,choices=(1,2,3),default=3);args=parser.parse_args()
    destination=ROOT/f"Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-receiver-edit-v{args.version}.json"
    ids=[];records=[]
    for source in SOURCES:
        data=(ROOT/source).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':source,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()})
        if source==CPP:ids=['AxoneReceiverEdit.'+name for name in re.findall(r'TEST_F\(AxoneReceiverEdit,\s*(\w+)\)',data.decode('utf-8'))]
    if len(ids)!=8 or len(set(ids))!=8:raise ValueError('receiver_edit_inventory_changed')
    document={'kind':'axone_receiver_edit_contract','schema_version':1,'protocol_id':f'P2-receiver-edit-v{args.version}',
              'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,'source_records':records,
              'frequency_hz':2000,'source_isi_s':[.01,.08],'expected_source_ticks':[20,180],
              'source':{'dataset_class':'NDatasetMatrix','generator_class':'NPulseGeneratorTransit','amplitude':1,'pulse_width_s':.001,
                        'frequency_deviation':0,'state_generation':1,'time_generation_s':1,'delay_s':2,'loop':False,'advance_sample_after_burst':False},
              'receiving_neuron':{'base_image':'NSPNeuronGen','soma_parts':2,'dendrite_lengths':[1,1],
                                  'exc_capacity_f':1e-9,'inh_capacity_f':1e-9,'exc_resistance_ohm':1e7,'inh_resistance_ohm':1e8,
                                  'feedback_gain':2,'initial_synapses':[1,1],'initial_resistance_ohm':[86e6,86e6],
                                  'threshold':1,'threshold_purpose':'explicit subthreshold engineering characterization'},
              'external_terminals':{'carrier':'NAxoneDelay','count':2,'delay_s':.001,'routing':'Both paths carry the complete source.'},
              'other_receiver':'Separate network-owned neuron on the same upstream generator; its identity and actual replayed waveform must remain unchanged.',
              'edits':{'ns':{'bank':0,'synapses':2,'resistance_ohm':86e6},'rs':{'bank':0,'synapses':1,'resistance_ohm':43e6},
                       'fixed_reference_bank':1,'unsafe_resistance_ohm':1,'maximum_synapses':128,'normal_resistance_bounds_ohm':[8.6e6,860e6]},
              'preview_boundary_proxies':{'image':'NPGenerator','cpp_class':'NPulseGenerator','frequency':0,
                                           'scope':'unowned zero-valued data ports only; never Calculate and never inserted into the physical network'},
              'capture':{'directory':'AxoneReceiverEdit','json':'before/preview/after identities, result, complete rollback snapshot',
                         'other_receiver_waveform_columns':['tick','time','source','other_soma1'],'waveform_window_s':.3,
                         'waveform_reset':'full root reset at time zero for each comparison'},
              'maximum_wall_seconds':1800,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':128*1024**2,
              'native_execution_performed':False,'training_performed':False,'scientific_result':None,
              'claim_scope':'Physical receiving-bank edit admission, untouched parameters, source ownership, fixed reference, foreign Output/OutInCopy listeners and exact rollback. Not a native axonal learning session.',
              'limitations':['The controller must supply its actual lease and closed edit-boundary check; fixtures have exclusive manual ownership.',
                             'Ns supports flat homogeneous image-owned synapses; dynamic WeightInput and synaptic trainers are explicitly unsupported.',
                             'A catastrophic rollback failure remains explicit modelMayHaveChanged=true with a same-storage snapshot; calculation must not resume until caller recovery.',
                             'No delay search, somatic sampler, learned classifier, full network archive or full P2 acceptance.']}
    payload=(json.dumps(document,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    if destination.exists() and destination.read_bytes()!=payload and not args.overwrite:raise FileExistsError('publish a new version or regenerate unpublished inputs')
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(payload)
    print(json.dumps({'source_native_cases':8,'model_execution_performed':False}))

if __name__=='__main__':main()
