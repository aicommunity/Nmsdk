"""Generate the declared twenty-condition passive-cable stencil from closed receiver references."""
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
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'passive_preparation_adapter_changed')
    spec=importlib.util.spec_from_file_location('passive_preparation_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);pointers=[]
    for pointer in (args.gate_pointer,args.analysis_pointer):
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
            maximum_bytes=8*1024**3,maximum_files=20000));pointers.append(read(pointer))
    native,audit=pointers;analysis=read(data/audit['attempt_relative']/'result.json')
    require(native['status']['native_checks_passed'] is True and audit['status']['analysis_complete'] is True and
        analysis['kind']=='axone_receiver_kernel_analysis' and analysis['analysis_complete'] is True and
        analysis['input_manifest_sha256']==native['manifest']['sha256'],'passive_preparation_closed_reference_required')
    references={}
    for capacity,suffix in ((1e-9,'c1000pf'),(25e-12,'c25pf')):
        matches=[r for r in analysis['rows'] if r['id']=='independent_'+suffix]
        require(len(matches)==1,'passive_preparation_reference_not_unique');r=matches[0]
        require(r['branch'] is False and r['capacity_f']==capacity and r['all_actual_samples_checked'] is True,
            'passive_preparation_reference_profile_changed')
        relative=native['attempt_relative']+'/native-gate/native/AxoneReceiverKernel/independent_'+suffix+'/receiver-archive.json'
        require(sha(data/relative)==r['receiver_archive_sha256'],'passive_preparation_archive_changed')
        references[suffix]={'archive_relative':relative,'archive_sha256':r['receiver_archive_sha256'],
            'neuron_class':r['receiver_neuron_class'],'capacity_f':capacity,'short_soma_fwhm_s':r['soma']['fwhm_s'],
            'fixed_comparison_tolerance_s':r['soma']['suggested_sync_tolerance_s']}
    value={'kind':'passive_dendritic_transfer_conditions','schema_version':1,'protocol_id':'P3-passive-transfer-v1',
        'status':'source_prepared_before_model_execution','data_root':str(data),'archive_id':args.archive_id,
        'native_reference_manifest_sha256':native['manifest']['sha256'],'analysis_reference_manifest_sha256':audit['manifest']['sha256'],
        'receiver_references':references,'frequency_hz':20000,'last_tick':30000,'receiving_paths':4,'source_spikes':1,
        'dataset_class':'NDatasetMatrix','generator_class':'NPulseGeneratorTransit','source_isi_s':[.01],
        'source_amplitude':1.,'source_pulse_width_s':.001,'source_repeat_delay_s':2.,'state_generation':2,
        'lengths':[1,2,4,8,16,32,64,128,256,512],'initial_synapses_per_bank':1,'initial_resistance_ohm':86e6,
        'threshold':1.,'source_routing':'one entire pulse on every path; no temporary bank disconnection',
        'feature':'global measured soma maximum and connected half-height width; no predicted delay',
        'minimum_feature_amplitude':1e-9,'minimum_training_amplitude':1e-6,
        'missing_or_boundary_peak':'complete observation retained; no delay-map entry and no claim of physical impossibility',
        'comparison_tolerance':'unchanged short-receiver tolerance, never enlarged using the long-cable width',
        'training_performed':False,'classification_evaluated':False,'native_execution_performed':False,
        'preparer_sha256':sha(Path(__file__))}
    output=args.output.resolve()
    require(output.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and not output.exists(),'fresh_passive_condition_required')
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'conditions':20,'config':str(output),'sha256':sha(output),'model_executed':False}))

if __name__=='__main__':main()
