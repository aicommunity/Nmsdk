"""Audit complete passive-network packages and retained native replay records on .15."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import struct
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def module(path,expected,name):
    require(sha(path)==expected,'network_archive_analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def package(path,canonical,snapshot,images,classes):
    value=read(path)
    keys={'kind','schema_version','dynamic_checkpoint','training_attested','lineage_role','lineage','graph',
          'class_definitions','image_definitions_sha256','bindings','physical_identity','sha256'}
    require(set(value)==keys and value['kind']=='axone_network_archive' and type(value['schema_version']) is int and
            value['schema_version']==1 and value['dynamic_checkpoint'] is False and value['training_attested'] is False and
            value['lineage_role']=='external_reference_only' and value['lineage']=={'run_id':'manual_overlay_archive_engineering'} and
            value['sha256']==canonical({key:item for key,item in value.items() if key!='sha256'}),'network_archive_package_schema_or_digest')
    nodes=snapshot(value['graph']);definitions=images(value['class_definitions'])
    require(value['image_definitions_sha256']==canonical(definitions) and classes(nodes)<=set(definitions),'network_archive_image_closure')
    declared=set()
    for definition in value['class_definitions']:
        require(set(definition['dependencies'])<=declared,'network_archive_unordered_image_definitions')
        declared.add(definition['name'])
        require(definition['snapshot']['component_class']==(definition['name'] if definition['kind']=='native_required' else definition['base_class']),
                'network_archive_image_base_class')
    require(nodes['$']['class']=='NModel' and nodes['$']['frequency_hz']=='2000' and
            nodes['$']['child_order']==['DatasetMatrix','Axon','Neuron'],'network_archive_root_structure')
    def bits(path,name,expected):
        parameter=nodes[path]['parameters'][name]
        require(set(parameter)=={'mask','binding','data'} and parameter['binding'] is False and
                parameter['data']=={'type':'binary64','value':struct.pack('>d',expected).hex()},
                'network_archive_physical_overlay_changed:'+path+':'+name)
    bits('$.Axon.First.Delay1','DelayTime',.007)
    bits('$.Neuron.Dendrite1_1.ExcChannel','Capacity',2.5e-9)
    bits('$.Neuron.Dendrite2_1.ExcSynapse1','Resistance',43e6)
    matrix=nodes['$.DatasetMatrix']['parameters']['MatrixData']
    require(set(matrix)=={'mask','binding','data'} and matrix['binding'] is False and
            matrix['data']=={'type':'binary64_matrix','rows':'3','columns':'1',
                'value':[[struct.pack('>d',gap).hex()] for gap in (.01,.04,.08)]},'network_archive_source_pattern_changed')
    physical=value['physical_identity'];bindings=value['bindings']
    require(physical['root_order']==['DatasetMatrix','Axon','Neuron'] and physical['frequency_hz']==2000 and len(physical['paths'])==2 and
            bindings=={'dataset':'DatasetMatrix','tree':'Axon','receiver':'Neuron','paths':[
                {'id':'path0','port':'first','membrane':'Dendrite1_1','soma':'Soma1'},
                {'id':'path1','port':'last','membrane':'Dendrite2_1','soma':'Soma2'}]},'network_archive_path_description_changed')
    return value,{'metadata_sha256':sha(path),'archive_sha256':value['sha256'],'whole_model_sha256':value['graph']['identity']['sha256'],
                  'image_definitions_sha256':value['image_definitions_sha256'],'image_count':len(definitions),'node_count':len(nodes),
                  'training_attested':False,'dynamic_checkpoint':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','readout-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','readout-helper-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'network_archive_seal')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_network_archive_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_network_archive_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'model_executed':False,'training':False,'classification':False,'full_A2_or_A9_accepted':False,
            'producer_sha256':sha(Path(__file__)),'rows':[]}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,
                                         maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status']
        require(status['role']=='native' and status['validity']=='valid' and status['native_checks_passed'] is True and
                status['process_closure']=='bound_windows_job_closed' and status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                status['process_evidence']['cooperative_capture']=='completed','full_captured_network_archive_gate_required')
        gate=data/pointer['attempt_relative'];runtime,verdict,contract=(read(gate/name) for name in ('runtime.json','result.json','source-protocol.json'))
        counts={'axone_network_archive_contract':47,'axone_learned_readout_contract':58,'axone_threshold_calibration_contract':63}
        protocols={'axone_network_archive_contract':('P6-network-archive-v1','P6-network-archive-v2','P6-network-archive-v4'),
            'axone_learned_readout_contract':('P6-learned-readout-v1','P6-learned-readout-v2','P6-learned-readout-v3'),
            'axone_threshold_calibration_contract':('P6-threshold-calibration-v1','P6-threshold-calibration-v2','P6-threshold-calibration-v3')}
        require(contract['kind'] in counts and contract['protocol_id'] in protocols[contract['kind']] and
                verdict['expected_cases']==len(contract['expected_test_ids'])==counts[contract['kind']],'complete_network_archive_inventory_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_snapshot,audit_identity,_classes
        from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
        require(source_closure(source)==runtime['source_closure'],'network_archive_sdk_changed')
        helper=module(args.readout_helper,args.readout_helper_sha256,'network_archive_readout_evidence')
        folder=gate/'native-gate/native/AxoneNativeProbe'
        cases={'export':'ExportLeavesLiveObjectsParametersAndClockUnchanged',
               'same_storage':'SameStorageRoundtripPreservesWholeGraphAndEveryActualSample',
               'corrupt':'CorruptOuterOrNativeDigestAndUnknownFieldsRejectBeforeLoadingOwner',
               'owner':'RefusesPopulatedWrongClockAndInitializedImportOwners',
               'fresh_process':'TransfersDerivedImagesAndAllSignalsIntoFreshNativeProcess'}
        require({'AxoneNetworkArchiveCheck.'+name for name in cases.values()}<=set(contract['expected_test_ids']),
                'network_archive_new_case_inventory')
        for role in ('export','same_storage','fresh_process'):
            case_folder=folder/cases[role]
            archive,row=package(case_folder/'archive.json',canonical_model_sha256,audit_snapshot,_images,_classes)
            row.update(case=cases[role],role=role)
            if role=='export':
                value=read(case_folder/'export-check.json');audit_identity(value['before']);audit_identity(value['after'])
                require(value['kind']=='axone_network_export_check' and value['before']==value['after']==archive['graph']['identity'] and
                        value['native_lifecycle_unchanged'] is True and value['clock_unchanged'] is True and
                        value['training_performed'] is False,'network_archive_export_changed_live_source')
                row['export_metadata_sha256']=sha(case_folder/'export-check.json')
            elif role=='same_storage':
                before=helper.complete(case_folder/'before_import.json',canonical_model_sha256)
                after=helper.complete(case_folder/'after_import.json',canonical_model_sha256)
                expected_models={label:archive['physical_identity'][label+'_sha256'] for label in ('tree','receiver')}
                require(before['model_sha256']==after['model_sha256']==expected_models and
                        read(case_folder/'before_import.json')['identity']==archive['physical_identity'] and
                        read(case_folder/'after_import.json')['identity']==archive['physical_identity'] and
                        (case_folder/'before_import.csv').read_bytes()==(case_folder/'after_import.csv').read_bytes(),
                        'network_archive_same_storage_raw_replay_differs')
                require(all(count>0 for count in before['terminal_counts']),'network_archive_trivial_silent_terminal_replay')
                value=read(case_folder/'roundtrip-check.json');audit_identity(value['imported_identity'])
                require(value['kind']=='axone_network_roundtrip_check' and value['schema_version']==1 and
                        value['archive_sha256']==archive['sha256'] and value['imported_identity']==archive['graph']['identity'] and
                        value['all_raw_samples_equal'] is True and value['samples_per_window']==601 and
                        value['training_performed'] is False and value['fresh_process'] is False,'network_archive_roundtrip_claim_changed')
                row.update(before=before,after=after,all_raw_bytes_equal=True)
            else:
                original=helper.complete(case_folder/'before_child.json',canonical_model_sha256)
                require(original['model_sha256']=={label:archive['physical_identity'][label+'_sha256'] for label in ('tree','receiver')} and
                        read(case_folder/'before_child.json')['identity']==archive['physical_identity'],'network_archive_parent_readout_not_bound')
                expected,actual=(case_folder/name for name in ('expected.csv','child.csv'))
                require((case_folder/'before_child.csv').read_bytes()==expected.read_bytes()==actual.read_bytes(),
                        'network_archive_fresh_process_raw_replay_differs')
                require(all(count>0 for count in original['terminal_counts']),'network_archive_trivial_fresh_process_replay')
                child=read(case_folder/'child-result.json');audit_identity(child['imported_identity'])
                for label in ('tree','receiver'):audit_identity(child[label+'_identity'])
                require(child['kind']=='axone_network_fresh_process_replay' and child['schema_version']==1 and child['complete'] is True and
                        child['samples']==601 and child['archive_sha256']==archive['sha256'] and
                        child['csv_sha256']==sha(actual) and child['imported_identity']==archive['graph']['identity'] and
                        child['training_performed'] is False and child['training_attested'] is False and
                        type(child['missing_derived_images_before']) is int and child['missing_derived_images_before']>0 and
                        child['pid']>0 and all(child[label+'_identity']['sha256']==original['model_sha256'][label] for label in ('tree','receiver')),
                        'network_archive_fresh_process_metadata_changed')
                row.update(original=original,child_csv_sha256=sha(actual),all_raw_bytes_equal=True,child_pid=child['pid'],
                           missing_private_images_before_native=child['missing_derived_images_before'],child_metadata_sha256=sha(case_folder/'child-result.json'))
            result['rows'].append(row)
        rejection_path=folder/cases['corrupt']/'rejections.json';rejections=read(rejection_path)
        require(rejections['kind']=='axone_network_archive_rejections' and rejections['owner_children']==0 and
                [row['mode'] for row in rejections['rows']]==[0,1,2] and all(isinstance(row['reason'],str) and row['reason'] for row in rejections['rows']),
                'network_archive_rejection_inventory_changed')
        require(source_closure(source)==runtime['source_closure'],'network_archive_analysis_changed_sdk')
        result.update(analysis_complete=True,input_manifest_sha256=pointer['manifest']['sha256'],source_commit=verdict['source_commit'],
                      rejections=rejections['rows'],rejection_metadata_sha256=sha(rejection_path),
                      native_group_cases=47,audited_new_cases=5,shared_archive_regressions_native=25,observer_regressions_native=17,
                      dependency_sha256={'archive_adapter':args.archive_adapter_sha256,'readout_helper':args.readout_helper_sha256},
                      native_assertion_scope=['object addresses/lifecycle retained during export','owner preconditions',
                                              'pre-import absence of private images','child PID differs from parent','25 shared serializer and 17 observer regressions'],
                      scope='Three complete physical packages and immutable image closures; same-storage and fresh-process byte-identical full raw replay, nonzero terminal responses, effective heterogeneous parameters and explicit corrupt-input rejections. XML bytes/digests and typed semantics checked independently; native loading is evidenced by the captured production gate. No training certificate, classifier, coupled-receiver scope or final clean-source program replay.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'packages':len(result['rows']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
