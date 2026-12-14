"""Audit sealed fixed-delay receiver traces using the shared evidence modules."""
from __future__ import annotations
import argparse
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
def module(path,expected,name):
    require(sha(path)==expected,'analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')

def feature_audit(values,times,declared,evidence):
    require(declared['valid'] is True,'invalid_native_response_features')
    baseline=evidence.number(declared['baseline']);signal=[value-baseline for value in values]
    waves=evidence.measured_wave_plateaus(signal,1e-6)
    def check(peak,first,last):
        require(peak['first_sample']==first and peak['last_sample']==last and
                evidence.equal(peak['amplitude'],signal[first]) and evidence.equal(peak['raw_potential'],values[first]) and
                evidence.equal(peak['time_s'],times[first]) and evidence.equal(peak['plateau_end_s'],times[last]),
                'native_maximum_does_not_match_trace')
    require(len(waves)==len(declared['positive_maxima']),'native_maxima_inventory_mismatch')
    for peak,(first,last) in zip(declared['positive_maxima'],waves):check(peak,first,last)
    first=signal.index(max(signal));last=first
    while last+1<len(signal) and signal[last+1]==signal[first]:last+=1
    check(declared['global_maximum'],first,last)
    require(declared['global_maximum_clipped']==(first==0 or last==len(signal)-1) and
            declared['boundary_response_clipped']==((signal[0]>=1e-6 and signal[0]>=signal[1]) or
                                                   (signal[-1]>=1e-6 and signal[-1]>=signal[-2])),
            'native_maximum_clipping_mismatch')
    return {'baseline':baseline,'positive_maxima':declared['positive_maxima'],
            'global_maximum':declared['global_maximum'],'global_maximum_clipped':declared['global_maximum_clipped'],
            'boundary_response_clipped':declared['boundary_response_clipped'],
            'input_event_assignment':'not_assessed'}

def analyze_case(case,metadata,folder,protocol,source,helpers,events,evidence,canonical):
    frequency=protocol['frequency_hz'];config_path=source/case['manual_delay_config'];config=read(config_path)
    require(metadata['kind']=='axone_ideal_receiver_diagnostic' and metadata['schema_version']==1 and
            metadata['id']==case['id'] and metadata['frequency_hz']==frequency and metadata['window_s']==1.1 and
            metadata['nominal_span_ms']==case['nominal_span_ms'] and metadata['capacity_f']==case['capacity_f'] and
            metadata['threshold']==.0117 and metadata['manual_delay_config']==config and metadata['input_config_sha256']==sha(config_path) and
            metadata['training'] is False and metadata['classification_assessed'] is False and
            metadata['threshold_calibration_performed'] is False,'ideal_receiver_case_mismatch')
    identity=metadata['receiver_identity_before']
    require(identity['valid'] is True and identity['diagnostics']==[] and identity['sha256']==canonical(identity['model']),
            'ideal_receiver_unverified_identity')
    nodes={node['path']:node for node in identity['model']['nodes']}
    require(len(nodes)==len(identity['model']['nodes']) and all(int(node['frequency_hz'])==frequency for node in nodes.values()),
            'ideal_receiver_descendant_clock_mismatch')
    require(helpers.scalar(nodes['$.LTZone'],'Threshold','binary64')==.0117,'ideal_receiver_threshold_mismatch')
    for i in range(1,5):
        for path in (f'$.Soma{i}',f'$.Dendrite{i}_1'):
            require(helpers.scalar(nodes[path],'FeedbackGain','binary64')==2. and
                    helpers.scalar(nodes[path],'UseAveragePotential','boolean') is True,'ideal_receiver_membrane_profile_mismatch')
            for name,resistance in (('ExcChannel',1e7),('InhChannel',1e8)):
                node=nodes[path+'.'+name]
                require(helpers.scalar(node,'Capacity','binary64')==case['capacity_f'] and
                        helpers.scalar(node,'Resistance','binary64')==resistance and
                        helpers.scalar(node,'RestingResistance','binary64')==resistance,
                        'ideal_receiver_channel_profile_mismatch')
        synapse=nodes[f'$.Dendrite{i}_1.ExcSynapse1']
        for name,value in (('Resistance',86e6),('SecretionTC',.001),('DissociationTC',.001),('TypicalPulseDuration',.001)):
            require(helpers.scalar(synapse,name,'binary64')==value,'ideal_receiver_synapse_profile_mismatch:'+name)
        require(not any(path.startswith(f'$.Dendrite{i}_1.ExcSynapse') and
                        path!=f'$.Dendrite{i}_1.ExcSynapse1' for path in nodes),'ideal_receiver_extra_input_synapse')
    phases=metadata['phases'];require([phase['phase'] for phase in phases]==protocol['phase_order'],'ideal_receiver_phase_inventory')
    records=[]
    for phase,count in zip(phases,protocol['source_count_assertions']):
        name=phase['phase'];stem=folder/(case['id']+'_'+name)
        require(read(stem.with_suffix('.json'))==phase and phase['complete'] is True and phase['error']=='' and
                phase['receiver_identity_after']==identity and
                phase['source_isi_s']==(config['source_isi_s'] if name=='target' else [-1]*4),
                'ideal_receiver_incomplete_or_changed_phase')
        trace=helpers.trace(stem.with_suffix('.csv'),frequency,1.1,protocol['recorded_columns'])
        inputs=helpers.checked_events(trace['source'],phase['source_events'],frequency,events)
        require(len(inputs)==count and all(event['peak']==1 and not event['right_censored'] and
                    abs(event['width_s']-.001)<=2/frequency for event in inputs),'ideal_receiver_source_control_failed')
        if name=='target':require([event['onset_tick'] for event in inputs]==config['calibrated_source_ticks'],
                                  'ideal_receiver_source_ticks_changed')
        require(len(phase['paths'])==len(phase['soma_features'])==4,'ideal_receiver_path_inventory')
        paths=[]
        for i,path in enumerate(phase['paths']):
            setting=config['ideal_delay_paths'][i];delay=setting['desired_delay_ticks']
            require(path['path']==i+1 and path['delay_ticks']==delay and path['effective_delay_s']==setting['configured_delay_s'] and
                    math.floor(path['effective_delay_s']*frequency)==delay,'ideal_receiver_effective_delay_mismatch')
            values=trace[f'path{i+1}'];outputs=helpers.checked_events(values,path['events'],frequency,events)
            require(len(outputs)==count and all(value==(trace['source'][tick-delay] if tick>=delay else 0.)
                    for tick,value in enumerate(values)),'ideal_receiver_full_fifo_shift_failed')
            if name=='target':require(outputs[i]['onset_tick']==config['selected_arrival_tick'],'ideal_receiver_terminal_alignment_failed')
            paths.append({'path':i+1,'events':outputs,'full_waveform_shift_verified':True})
        neuronal=helpers.checked_events(trace['neuron_output'],phase['neuron_events'],frequency,events)
        soma=[feature_audit(trace[f'soma{i+1}'],trace['time'],feature,evidence) for i,feature in enumerate(phase['soma_features'])]
        lt=feature_audit(trace['lt_input'],trace['time'],phase['lt_input_features'],evidence)
        records.append({'phase':name,'source_events':inputs,'paths':paths,'soma_features':soma,'lt_input_features':lt,
                        'neuron_events':neuronal,'csv_sha256':sha(stem.with_suffix('.csv')),
                        'metadata_sha256':sha(stem.with_suffix('.json'))})
    return {'id':case['id'],'capture_valid':True,'nominal_span_ms':case['nominal_span_ms'],'capacity_f':case['capacity_f'],
            'frequency_hz':frequency,'receiver_model_sha256':identity['sha256'],'phases':records,
            'metadata_sha256':sha(folder/(case['id']+'.json')),'classification_assessed':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','conduction-helper','event-helper','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','conduction-helper-sha256','event-helper-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'axon_ideal_receiver_archive')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_receiver_analysis_output_required')
    output.mkdir(parents=True,exist_ok=False)
    result={'kind':'axone_ideal_receiver_analysis','schema_version':1,'analysis_complete':False,
            'producer_sha256':sha(Path(__file__)),'archive_id':args.archive_id,'scientific_verdict':None,
            'model_executed':False,'training':False,'classification_assessed':False,'full_P2_accepted':False}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,
                                         maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status']
        require(status['role']=='native' and status['validity']=='valid' and status['process_closure']=='bound_windows_job_closed' and
                status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                status['process_evidence']['cooperative_capture']=='completed','valid_captured_receiver_gate_required')
        gate=(data/pointer['attempt_relative']).resolve(strict=True)
        verdict=read(gate/'result.json');protocol=read(gate/'source-protocol.json');runtime=read(gate/'runtime.json')
        require(protocol['kind']=='axone_ideal_receiver_contract' and protocol['schema_version']==1 and
                verdict['expected_cases']==len(protocol['cases'])==4,'full_receiver_pilot_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        from Scripts.StructTrain.TimeLearner import native_evidence
        closure=source_closure(source);require(closure==runtime['source_closure'],'source_closure_changed')
        helpers=module(args.conduction_helper,args.conduction_helper_sha256,'axon_receiver_shared_conduction')
        events=module(args.event_helper,args.event_helper_sha256,'axon_receiver_shared_events')
        folder=gate/'native-gate/native/AxoneIdealReceiver';failed=set(verdict['gate']['inventory']['failed_test_ids'])
        expected_json={case['id']+'.json' for case in protocol['cases']}
        expected_phases={case['id']+'_'+name for case in protocol['cases'] for name in protocol['phase_order']}
        require({p.name for p in folder.glob('*.json')}==expected_json|{name+'.json' for name in expected_phases} and
                {p.stem for p in folder.glob('*.csv')}==expected_phases,'receiver_artifact_inventory_mismatch')
        rows=[]
        for case in protocol['cases']:
            try:
                row=analyze_case(case,read(folder/(case['id']+'.json')),folder,protocol,source,helpers,events,native_evidence,canonical_model_sha256)
                row['native_assertions_passed']=case['expected_test_id'] not in failed
                if not row['native_assertions_passed']:row.update(capture_valid=False,reason='native_case_assertion_failure')
            except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError) as error:
                row={'id':case['id'],'capture_valid':False,'reason':str(error)}
            rows.append(row)
        require(source_closure(source)==closure,'analysis_changed_source_files')
        result.update(source_commit=verdict['source_commit'],source_archive_manifest_sha256=pointer['manifest']['sha256'],rows=rows,
                      analysis_complete=all(row['capture_valid'] for row in rows),failed_native_test_ids=sorted(failed),
                      dependency_sha256={name:getattr(args,name+'_sha256') for name in ('archive_adapter','conduction_helper','event_helper')},
                      claim_scope='Whole finite-window traces, actual source and ideal transfer, unchanged declared receiving physics and measured unassigned maxima. No learned or classified model.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    write(output/'result.json',result)
    print(json.dumps({'analysis_complete':result['analysis_complete'],'cases':len(result.get('rows',[])),
                      'invalid':[row['id'] for row in result.get('rows',[]) if not row['capture_valid']],'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
