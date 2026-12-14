"""Write the first declared M4 study condition from the closed receiver reference; execute on .15 only."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','analysis-pointer','archive-adapter','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'canonical_preparation_adapter_changed')
    spec=importlib.util.spec_from_file_location('canonical_preparation_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    pointers=[]
    for pointer in (args.gate_pointer,args.analysis_pointer):
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
            maximum_bytes=8*1024**3,maximum_files=20000));pointers.append(read(pointer))
    native,audit=pointers
    require(native['status']['native_checks_passed'] is True and audit['status']['analysis_complete'] is True,
        'canonical_preparation_requires_closed_native_and_audit')
    analysis=read(data/audit['attempt_relative']/'result.json')
    require(analysis['kind']=='axone_receiver_kernel_analysis' and analysis['analysis_complete'] is True and
        analysis['input_manifest_sha256']==native['manifest']['sha256'],'canonical_receiver_audit_lineage')
    matches=[r for r in analysis['rows'] if r['id']=='independent_c25pf']
    require(len(matches)==1,'canonical_receiver_reference_not_unique');reference=matches[0]
    require(reference['branch'] is False and reference['capacity_f']==25e-12 and reference['all_actual_samples_checked'] is True,
        'canonical_receiver_profile_changed')
    archive_relative=native['attempt_relative']+'/native-gate/native/AxoneReceiverKernel/independent_c25pf/receiver-archive.json'
    require(sha(data/archive_relative)==reference['receiver_archive_sha256'],'canonical_receiver_archive_changed')
    source=Path(read(data/native['attempt_relative']/'runtime.json')['windows_source_root'])
    corpus_workspace='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/common-inputs-v1/span25_f20000.json'
    value={'kind':'axone_canonical_study_condition','schema_version':1,'id':'span25_c25pf_ns_b128',
        'status':'declared_before_scientific_execution','frequency_hz':20000,'end_tick':30000,
        'data_root':str(data),'archive_id':args.archive_id,'M':4,'nominal_span_ms':25,
        'corpus_workspace_path':corpus_workspace,'corpus_sha256':sha(source/corpus_workspace),
        'source':{'dataset':'NDatasetMatrix','generator':'NPulseGeneratorTransit','state_generation':2,
            'amplitude':1.,'pulse_width_s':.001,'repeat_delay_s':2.,'frequency_deviation':0.,
            'clock_train':'rewind before each window','clock_calibration_and_test':'monotonic with explicit full reset'},
        'receiver_reference':{'native_gate_relative':native['attempt_relative'],'native_manifest_sha256':native['manifest']['sha256'],
            'analysis_relative':audit['attempt_relative'],'analysis_manifest_sha256':audit['manifest']['sha256'],
            'archive_relative':archive_relative,'archive_sha256':reference['receiver_archive_sha256'],
            'neuron_class':reference['receiver_neuron_class'],'capacity_f':reference['capacity_f'],
            'soma_fwhm_s':reference['soma']['fwhm_s'],
            'synchronization_tolerance_s':reference['soma']['suggested_sync_tolerance_s'],
            'tolerance_rule':'max(2dt,0.05*measured_soma_FWHM)','short_cable_length':1,'somas':4},
        'axon':{'shared_stem':'NAxoneChain','shared_stem_nodes':1,'private_leaf':'NAxoneChainAndDelay',
            'private_leaf_nodes':3,'private_paths':4,'initial_internode_delay_s':.002,
            'maximum_internode_delay_s':.6,'node_channel_capacity_f':25e-12,'node_threshold':.02,
            'node_threshold_off':0.,'node_integration':True,'node_stabilizer':True,'node_time_constant_s':.00144,
            'source_packet_routing':'entire unchanged packet on every path'},
        'maximum_training_presentations':128,'maximum_delay_ticks':12000,'normalization':'synapse_count',
        'amplitude_reference':'CapturedPerInput','amplitude_absolute_tolerance':0.,'amplitude_relative_tolerance':.01,
        'initial_synapses_per_bank':1,'maximum_synapses':128,'initial_resistance_ohm':86e6,
        'minimum_resistance_ohm':8.6e6,'maximum_resistance_ohm':860e6,'initial_threshold':1.,
        'calibration':{'target_windows_per_phase':1,'new_foils_per_phase':16,'maximum_presentations':51,
            'phases':['nonspiking_characterization','actual_candidate','fresh_confirmation'],
            'threshold_interval':[1e-9,1.],'anchor':'last_stimulus','begin_offset_s':0.,'end_offset_s':None,
            'reject_target_outside_window':True,'algorithm':'nonspiking-native-ltz-bracket-v2'},
        'test':{'nominal_target_windows':1,'new_independent_foils':256,'same_actual_first_last_ticks':True,
            'minimum_new_interval_ticks':40,'historical_matrix_windows_separate':8,
            'threshold_frozen_before_first_test':True,'criterion':'post-anchor-target-whole-window-foil-v1',
            'cold_target_replay_all_samples_required':True,'independent_training_replicates':1,
            'one_nominal_target_is_not_a_target_hit_rate_estimate':True},
        'negative_outcome_policy':'Retain failed training/calibration and evaluate frozen diagnostic model; never relabel it an accepted classifier.',
        'full_window_artifacts':'Every native sample, event history, physical identity and complete native observation; lossless Qt qCompress.',
        'maximum_wall_seconds':14400,'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':4*1024**3,
        'scientific_result':None,'models_executed_by_preparer':False,'preparer_sha256':sha(Path(__file__))}
    output=args.output.resolve()
    require(output.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and not output.exists(),'fresh_canonical_condition_output_required')
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'condition':str(output),'sha256':sha(output),'model_executed':False}))

if __name__=='__main__':main()
