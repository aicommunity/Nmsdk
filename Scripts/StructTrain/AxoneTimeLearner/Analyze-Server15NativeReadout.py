"""Independently check passive readout snapshots and complete raw evaluation windows."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def events(values,threshold):
    result=[]
    for tick,value in enumerate(values):
        if value>threshold and (tick==0 or values[tick-1]<=threshold):
            result.append({'onset_tick':tick,'end_tick':tick+1,'peak':value,'right_censored':False})
        elif value>threshold:result[-1]['peak']=max(result[-1]['peak'],value)
        elif tick and values[tick-1]>threshold:result[-1]['end_tick']=tick
    if result and values[-1]>threshold:
        result[-1]['end_tick']=len(values);result[-1]['right_censored']=True
    return result

def checked_identity(value,canonical):
    require(value['valid'] is True and value['diagnostics']==[] and value['sha256']==canonical(value['model']),
            'readout_typed_snapshot_invalid')
    require(len({node['path'] for node in value['model']['nodes']})==len(value['model']['nodes']),
            'readout_duplicate_physical_node')
    return value['sha256']

def complete(path,canonical):
    value=read(path)
    require(value['kind']=='axone_native_readout_check' and value['schema_version']==1 and value['capture_complete'] is True and
            value['samples']==601 and value['reasons']==[] and value['training_performed'] is False and
            value['training_certificate_created'] is False and value['recognition_verdict'] is None,'complete_readout_claim_changed')
    identity=value['identity'];model_hashes={}
    for label in ('tree','receiver'):
        before=value[label+'_model_identity'];after=value[label+'_model_identity_after']
        digest=checked_identity(before,canonical);checked_identity(after,canonical)
        require(before==after and digest==identity[label+'_sha256'],'readout_final_physics_changed')
        model_hashes[label]=digest
    require(identity['frequency_hz']==2000 and identity['root_order']==['DatasetMatrix','Axon','Neuron'] and
            len(identity['paths'])==2,'readout_passive_graph_scope_changed')
    stimulus=value['stimulus']
    require(stimulus['source_isi_s']==[.01,.04,.08] and stimulus['source_event_count']==3 and stimulus['path_count']==2 and
            stimulus['frequency_hz']==2000 and stimulus['end_tick']==600 and stimulus['amplitude']==1. and
            stimulus['pulse_width_s']==.001 and stimulus['output_event_threshold']==.5 and stimulus['begin_s']==0. and
            stimulus['end_s']==.3 and stimulus['run_id'] and stimulus['trial_id'],'readout_effective_request_changed')
    columns=['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output']
    data={key:[] for key in columns};primary=path.with_suffix('.csv')
    with primary.open(encoding='utf-8',newline='') as stream:
        reader=csv.DictReader(stream);require(reader.fieldnames==columns,'readout_columns_changed')
        for tick,row in enumerate(reader):
            require(None not in row and all(item is not None for item in row.values()),'readout_partial_row')
            actual={key:float(row[key]) for key in columns}
            require(all(math.isfinite(item) for item in actual.values()) and actual['tick']==tick and
                    abs(actual['time']-tick/2000)<=1e-12,'readout_invalid_clock_or_signal')
            for key,item in actual.items():data[key].append(item)
    require(len(data['time'])==601 and set(data['source'])=={0.,1.},'readout_incomplete_window_or_source')
    source=events(data['source'],.5)
    require(source==value['source_events'] and [item['onset_tick'] for item in source]==[20,100,260] and
            all(item['end_tick']-item['onset_tick']==2 and not item['right_censored'] for item in source),
            'readout_source_events_not_actual')
    terminal=[events(data[key],.5) for key in ('path1','path2')];neuron=events(data['neuron_output'],.5)
    require(terminal==value['terminal_events'] and neuron==value['neuron_events'],'readout_reported_output_events_not_actual')
    if path.stem=='silent_receiver':require(neuron==[],'silent_receiver_emitted_response')
    return {'metadata_relative':path.parent.name+'/'+path.name,'metadata_sha256':sha(path),'csv_sha256':sha(primary),
            'samples':601,'source_count':3,'path_count':2,'terminal_counts':[len(items) for items in terminal],
            'neuron_event_count':len(neuron),'source_events':source,'terminal_events':terminal,'neuron_events':neuron,
            'model_sha256':model_hashes,'before_after_full_semantics_equal':True,
            'fixture_scoped_trial':{'native_fixture':path.parent.name,'run_id':stimulus['run_id'],'trial_id':stimulus['trial_id']}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'readout_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('readout_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_readout_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_native_readout_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'model_executed':False,'training':False,'classification':False,'full_P6_accepted':False,
            'producer_sha256':sha(Path(__file__)),'rows':[]}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,
                                         maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status']
        require(status['role']=='native' and status['native_checks_passed'] is True and status['validity']=='valid' and
                status['process_closure']=='bound_windows_job_closed' and status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                status['process_evidence']['cooperative_capture']=='completed','full_captured_readout_gate_required')
        gate=data/pointer['attempt_relative'];runtime,verdict,contract=(read(gate/name) for name in ('runtime.json','result.json','source-protocol.json'))
        counts={'axone_native_readout_v2_contract':17,'axone_network_archive_contract':47,'axone_learned_readout_contract':58,'axone_threshold_calibration_contract':63}
        protocols={'axone_native_readout_v2_contract':('P6-native-readout-v2',),
            'axone_network_archive_contract':('P6-network-archive-v2','P6-network-archive-v4'),
            'axone_learned_readout_contract':('P6-learned-readout-v1','P6-learned-readout-v2','P6-learned-readout-v3'),
            'axone_threshold_calibration_contract':('P6-threshold-calibration-v1','P6-threshold-calibration-v2','P6-threshold-calibration-v3')}
        require(contract['kind'] in counts and contract['protocol_id'] in protocols[contract['kind']] and
                verdict['expected_cases']==len(contract['expected_test_ids'])==counts[contract['kind']],'complete_readout_inventory_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        require(source_closure(source)==runtime['source_closure'],'readout_sdk_changed')
        folder=gate/'native-gate/native/AxoneNativeProbe'
        names={name.split('.',1)[1] for name in contract['expected_test_ids'] if name.startswith('AxoneReadoutCheck.')}
        require(len(names)==7,'seven_readout_fixtures_required')
        paths=sorted(path for name in names for path in (folder/name).glob('*.json'))
        expected={'three_source_two_paths','silent_receiver','pattern_mutation','axon_edit','missing_tick','unexpected_reset','partial_window','sink_failure'}
        require({path.stem for path in paths}==expected and len(paths)==8,'readout_metadata_inventory_changed')
        invalid=[]
        required_reasons={'pattern_mutation':'axone_readout_pattern_changed','axon_edit':'axone_readout_frozen_physics_changed',
            'missing_tick':'axone_readout_missing_duplicate_or_nonuniform_tick','unexpected_reset':'axone_readout_network_lifecycle_changed',
            'partial_window':'axone_readout_incomplete_capture','sink_failure':'readout_fixture_sink_failure'}
        for path in paths:
            if path.stem in ('three_source_two_paths','silent_receiver'):
                result['rows'].append(complete(path,canonical_model_sha256));continue
            value=read(path)
            require(value['kind']=='axone_native_readout_check' and value['schema_version']==1 and value['capture_complete'] is False and
                    value['recognition_verdict'] is None and value['training_performed'] is False and
                    value['training_certificate_created'] is False and 0<=value['samples']<601 and
                    required_reasons[path.stem] in value['reasons'],'invalid_readout_claim_or_reason_changed')
            invalid.append({'case':path.stem,'samples':value['samples'],'reasons':value['reasons'],'metadata_sha256':sha(path)})
        csvs={path.parent.name+'/'+path.name for name in names for path in (folder/name).glob('*.csv')}
        expected_csvs={path.parent.name+'/'+path.with_suffix('.csv').name for path in paths
                       if path.stem in ('three_source_two_paths','silent_receiver','pattern_mutation','axon_edit')}
        require(csvs==expected_csvs,'readout_raw_artifact_inventory_changed')
        require(source_closure(source)==runtime['source_closure'],'readout_analysis_changed_sdk')
        result.update(analysis_complete=True,invalid_observations=invalid,input_manifest_sha256=pointer['manifest']['sha256'],
                      source_commit=verdict['source_commit'],native_group_cases=verdict['expected_cases'],audited_readout_cases=7,
                      archive_adapter_sha256=args.archive_adapter_sha256,
                      scope='Two full passive windows with three input events and two fixed paths; complete initial/final typed snapshots and all actual output events. Six invalid observations preserved. Before-Begin rejection and ID reuse remain native assertions. Ten training-probe regressions have their own independent analysis. No training or classification claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'complete_windows':len(result['rows']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
