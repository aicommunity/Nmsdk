"""Independently measure the passive-cable stencil without converting missing peaks into delay estimates."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import re
import socket
import struct
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def equal(a,b):return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=32*sys.float_info.epsilon*max(1.,abs(a),abs(b))
def scalar(node,name):
    p=node['parameters'][name];require(p['binding'] is False,'passive_transfer_unexpected_parameter_binding');data=p['data']
    if data['type']=='binary64':return struct.unpack('>d',bytes.fromhex(data['value']))[0]
    if data['type']=='signed_integer':return int(data['value'])
    if data['type']=='boolean':return data['value']
    raise RuntimeError('passive_transfer_unsupported_parameter_type')

def receiver(identity,reference,length,capacity,canonical):
    require(identity['valid'] is True and identity['diagnostics']==[] and
        canonical(identity['model'])==identity['sha256'],'passive_receiver_identity_invalid')
    model=identity['model'];nodes={n['path']:n for n in model['nodes']}
    require(nodes['$']['class']==reference['neuron_class'] and
        scalar(nodes['$'],'NumSomaMembraneParts')==4,'passive_receiver_class_or_channel_count_changed')
    expected={f'$.Dendrite{i}_{j}' for i in range(1,5) for j in range(1,length+1)}
    require({p for p in nodes if re.fullmatch(r'\$\.Dendrite[1-4]_[1-9][0-9]*',p)}==expected and
        scalar(nodes['$.LTZone'],'Threshold')==1.,'passive_actual_geometry_or_threshold_changed')
    for path in expected|{f'$.Soma{i}' for i in range(1,5)}:
        for channel,resistance in (('ExcChannel',1e7),('InhChannel',1e8)):
            node=nodes[path+'.'+channel]
            require(scalar(node,'Capacity')==capacity and scalar(node,'Resistance')==
                scalar(node,'RestingResistance')==resistance,'passive_channel_physics_changed')
        require(scalar(nodes[path],'FeedbackGain')==2. and scalar(nodes[path],'UseAveragePotential') is True,
            'passive_membrane_feedback_or_average_changed')
    banks={f'$.Dendrite{i}_{length}.ExcSynapse1' for i in range(1,5)}
    for bank in banks:
        require(scalar(nodes[bank],'Resistance')==86e6 and scalar(nodes[bank],'SecretionTC')==.001 and
            scalar(nodes[bank],'DissociationTC')==.001 and scalar(nodes[bank],'UsePulseSignal') is True,
            'passive_bank_physics_changed')
    stimulus=[b for b in model['bindings'] if b['kind']=='stimulus_port']
    require(len(stimulus)==4 and {b['target'] for b in stimulus}=={p+':Input' for p in banks} and
        all(b['source']=='burst' and b['slot']=='0' for b in stimulus),'passive_source_bank_routing_changed')

def features(rows,key,plateaus,source_time):
    require(math.isfinite(source_time),'passive_transfer_nonfinite_source_time')
    baseline=rows[0][key];maximum=max(r[key] for r in rows);first=next(i for i,r in enumerate(rows) if r[key]==maximum);last=first
    while last+1<len(rows) and rows[last+1][key]==maximum:last+=1
    signal=[r[key]-baseline for r in rows];clipped=first==0 or last==len(rows)-1
    out={'baseline':baseline,'maximum_observed_raw':maximum,'maximum_observed_time':rows[first]['time'],
        'positive_maxima':len(plateaus(signal,1e-9)),'global_maximum_clipped':clipped,
        'boundary_response_clipped':((signal[0]>=1e-9 and signal[0]>=signal[1]) or (signal[-1]>=1e-9 and signal[-1]>=signal[-2])),
        'minimum_feature_amplitude':1e-9,'minimum_training_amplitude':1e-6,'interior_peak_resolved':not clipped}
    if clipped:out['delay_map_eligible']=False;return out
    amplitude=maximum-baseline;half=baseline+.5*amplitude
    out.update(raw_peak=maximum,peak_amplitude=amplitude,peak_time=rows[first]['time'],
        peak_delay_from_source_s=rows[first]['time']-source_time,
        delay_map_eligible=amplitude>=1e-6 and rows[first]['time']>=source_time and not out['boundary_response_clipped'])
    left,right=first,last
    while left and rows[left-1][key]>=half:left-=1
    while right+1<len(rows) and rows[right+1][key]>=half:right+=1
    if left==0 or right==len(rows)-1:out['half_width_complete']=False;out['delay_map_eligible']=False;return out
    crossing=[]
    for a,b in ((left-1,left),(right,right+1)):
        low,high=rows[a],rows[b];require(high[key]!=low[key],'passive_transfer_flat_crossing')
        crossing.append(low['time']+(half-low[key])*(high['time']-low['time'])/(high[key]-low[key]))
    out.update(half_width_complete=True,half_rise=crossing[0],half_fall=crossing[1],fwhm_s=crossing[1]-crossing[0]);return out

def native_samples(raw,observation):
    fields=['tick','time','source','soma1','soma2','soma3','soma4','lt_input','lt_decision','lt_output','neuron_output']
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''));require(reader.fieldnames==fields,'passive_transfer_trace_columns')
    o=observation;require(o['kind']=='native_recognition_trial' and o['schema_version']==3 and
        o['soma_layout']=='full_physical_receiver' and o['armed'] is True and
        o['complete'] is True and o['valid'] is True and o['reason']=='window_closed' and o['frequency_hz']==20000 and
        o['begin']==0. and o['end']==o['closed_at']==1.5 and o['pattern_isi']==[.01] and o['reset_policy']=='reset_per_trial' and
        o['maximum_samples']==30001 and o['model_before']==o['model_after'],'passive_transfer_native_observation_scope')
    require(len(o['samples'])==30001,'passive_transfer_observation_count')
    rows=[];fronts={k:[] for k in ('source','lt_output','neuron_output')};high={k:False for k in fronts}
    collected={k:[] for k in ('stimulus_history','spike_history')};watermarks={k:None for k in collected}
    for tick,item in enumerate(reader):
        require(set(item)==set(fields) and item['tick']==str(tick),'passive_transfer_nonconsecutive_tick')
        row={k:float(v) for k,v in item.items()};require(all(math.isfinite(v) for v in row.values()) and
            equal(row['time'],tick/20000) and tick<len(o['samples']),'passive_transfer_nonfinite_or_clock')
        native=o['samples'][tick];require(native['time']==row['time'] and native['stimulus']==row['source'] and
            native['lt_output']==row['lt_output'] and native['lt_potential']==row['lt_decision'] and
            native['soma']==[row[f'soma{i}'] for i in range(1,5)],'passive_transfer_native_samples_disagree_with_csv')
        for key in fronts:
            require(row[key] in (0.,1.),'passive_transfer_nonbinary_signal')
            if row[key]==1. and not high[key]:fronts[key].append(tick)
            high[key]=row[key]==1.
        for key in collected:
            previous=None
            for t in native[key]:
                require(math.isfinite(t) and 0.<=t<=row['time'] and (previous is None or t>previous),'passive_transfer_bad_history')
                if watermarks[key] is None or t>watermarks[key]:collected[key].append(t)
                previous=t
            if previous is not None and (watermarks[key] is None or previous>watermarks[key]):watermarks[key]=previous
        rows.append(row)
    require(len(rows)==30001 and fronts['source']==[200] and sum(r['source'] for r in rows)==20 and not high['source'],
        'passive_transfer_actual_source_or_window_changed')
    require(o['stimulus_times']==collected['stimulus_history']==[.01] and o['spike_times']==collected['spike_history'] and
        len(fronts['lt_output'])==len(o['spike_times']) and all(equal(t,tick/20000) for t,tick in zip(o['spike_times'],fronts['lt_output'])),
        'passive_transfer_histories_not_actual_fronts')
    return rows

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','gate-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','gate-helper-sha256'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--combined-foundation',action='store_true')
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256 and sha(args.gate_helper.read_bytes())==args.gate_helper_sha256,
        'passive_transfer_analysis_dependency_changed')
    adapter=module(args.archive_adapter,'passive_archive');helper=module(args.gate_helper,'passive_gate')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_passive_audit_required');output.mkdir(parents=True)
    result={'kind':'passive_dendritic_transfer_analysis','schema_version':1,'analysis_complete':False,'model_executed':False,
        'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        native_count=143 if args.combined_foundation else 36
        gate,contract,pointer=helper.native_gate(data,args.gate_pointer,native_count,adapter,args)
        input_protocol_id=contract['protocol_id']
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        if args.combined_foundation:
            scopes=module(Path(__file__).with_name('foundation_contract.py'),'foundation_passive_scope')
            contract=scopes.scope_contract(contract,'passive_transfer',source)
        require(contract['kind']=='passive_dendritic_transfer_contract' and contract['protocol_id']==
            ('P2-P8-foundation-integration-v2/passive_transfer' if args.combined_foundation else 'P3-passive-transfer-v5'),'passive_contract_changed')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner.native_evidence import measured_wave_plateaus
        payload=module(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py','passive_payload').payload
        require(source_closure(source)==runtime['source_closure'],'passive_sdk_changed')
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            require(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'passive_declared_source_changed')
        rejections=[]
        for case,reason in (
            ('RejectsMissingReceivingChannel','recognition_full_receiver_soma_count'),
            ('RejectsDuplicateReceivingChannel','recognition_full_receiver_soma_binding'),
            ('RejectsReorderedReceivingChannels','recognition_full_receiver_soma_binding'),
            ('RejectsForeignMembrane','recognition_full_receiver_soma_binding'),
            ('KeepsExistingLearnerTopologyContract','missing_recognition_somas'),
            ('RejectsUnknownLayoutBeforeTakingControl','invalid_recognition_soma_layout')):
            folder=gate/'native-gate/native/RecognitionSomaLayout'/case;study=read(folder/'study.json')
            require(study['kind']=='recognition_soma_layout_rejection' and study['complete'] is True and
                study['reason']==reason and study['native_calculate_calls']==study['presentation_edits']==0 and
                study['model_unchanged'] is True and study['clock_unchanged'] is True,'passive_channel_guard_failed')
            records=study['artifacts'];expected=set() if reason=='invalid_recognition_soma_layout' else {'observation.json.zlib'}
            require({r['path'] for r in records}==expected and len(records)==len(expected) and
                {p.name for p in folder.iterdir()}=={'study.json',*expected},'passive_channel_guard_inventory')
            if records:
                observation=json.loads(payload(folder,records[0]))
                require(observation['armed'] is False and observation['complete'] is False and observation['valid'] is False and
                    observation['samples']==[] and observation['reason']==reason and
                    observation['schema_version']==(2 if reason=='missing_recognition_somas' else 3),
                    'passive_channel_guard_native_record')
            rejections.append({'case':case,'reason':reason,'no_model_calculation':True})
        for case in ('RejectsInputCountDriftBeforeNextCalculation','RejectsTopologyDriftBeforeNextCalculation'):
            folder=gate/'native-gate/native/RecognitionSomaLayout'/case;study=read(folder/'study.json')
            require(study['kind']=='recognition_soma_layout_binding_drift' and study['complete'] is True and
                study['reason']=='recognition_trial_graph_or_lifecycle_changed' and study['native_calculate_calls']==0 and
                study['presentation_edits']==1 and study['model_unchanged'] is True and study['clock_unchanged'] is True,
                'passive_binding_drift_guard_failed')
            records=study['artifacts'];require(len(records)==1 and records[0]['path']=='observation.json.zlib' and
                {p.name for p in folder.iterdir()}=={'study.json','observation.json.zlib'},'passive_binding_drift_inventory')
            observation=json.loads(payload(folder,records[0]))
            require(observation['armed'] is True and observation['complete'] is False and observation['valid'] is False and
                observation['samples']==[] and observation['reason']==study['reason'] and observation['schema_version']==3,
                'passive_binding_drift_native_record')
            rejections.append({'case':case,'reason':study['reason'],'no_model_calculation':True})
        feature_checks=[]
        for case,rising in (('RejectsPartialLaterResponseWithResolvedEarlierPeak',True),('RetainsCompleteEarlierPeakWithoutBoundaryClip',False)):
            folder=gate/'native-gate/native/PassiveTransferFeatureChecks'/case;study=read(folder/'study.json');records=study['artifacts']
            require(study['kind']=='passive_transfer_feature_boundary_check' and study['complete'] is True and
                study['boundary_rising'] is rising and study['native_model_executed'] is False and study['scientific_measurement'] is False and
                len(records)==1 and records[0]['path']=='input-and-features.json.zlib' and
                {p.name for p in folder.iterdir()}=={'study.json','input-and-features.json.zlib'},'passive_feature_check_inventory')
            record=json.loads(payload(folder,records[0]));measured=features(record['samples'],'soma1',measured_wave_plateaus,.01)
            require(measured==record['features'] and measured['global_maximum_clipped'] is False and
                measured['half_width_complete'] is True and measured['boundary_response_clipped'] is rising and
                measured['delay_map_eligible'] is (not rising),'passive_feature_boundary_guard_failed')
            feature_checks.append({'case':case,'boundary_rising':rising,'delay_map_eligible':not rising,'native_model_executed':False})
        config=read(source/contract['condition_workspace_path']);checked=[];controls=[]
        for suffix,capacity in (('c1000pf',1e-9),('c25pf',25e-12)):
            for length in (1,2,4,8,16,32,64,128,256,512):
                case=f'length{length}_{suffix}';folder=gate/'native-gate/native/PassiveDendriticTransfer'/case;study=read(folder/'study.json')
                require(study['kind']=='passive_dendritic_transfer_observation' and study['complete'] is True and study['id']==case and
                    study['training_performed'] is False and study['classification_evaluated'] is False and
                    study['frequency_hz']==20000 and study['samples']==30001 and study['receiving_paths']==4 and study['source_spikes']==1 and
                    study['attachment_length']==length and study['receiver_reference']==config['receiver_references'][suffix] and
                    study['logger_debug_enabled'] is True and study['logger_system_mask']==4294967291,'passive_native_scope_changed')
                records={r['path']:r for r in study['artifacts']};require(len(records)==len(study['artifacts']) and
                    set(records)=={'condition.json','receiver-before.json.zlib','receiver-after.json.zlib','single-pulse.csv.zlib','observation.json.zlib'} and
                    {p.name for p in folder.iterdir()}=={'study.json',*records},'passive_primary_inventory')
                def raw(name):return payload(folder,records[name])
                require(raw('condition.json')==(source/contract['condition_workspace_path']).read_bytes(),'passive_condition_changed')
                before=json.loads(raw('receiver-before.json.zlib'));after=json.loads(raw('receiver-after.json.zlib'))
                require(before==after,'passive_receiver_changed');receiver(before,study['receiver_reference'],length,capacity,canonical)
                observation=json.loads(raw('observation.json.zlib'));primary=raw('single-pulse.csv.zlib');rows=native_samples(primary,observation)
                require(observation['model_before']==before['sha256'] and observation['pattern_hash']==canonical([.01]) and
                    study['nonspiking_control_satisfied']==(not observation['spike_times']) and study['actual_lt_spikes']==len(observation['spike_times']),
                    'passive_observation_binding_or_spikes')
                measured=[features(rows,f'soma{i}',measured_wave_plateaus,observation['stimulus_times'][0]) for i in range(1,5)]
                decision=features(rows,'lt_decision',measured_wave_plateaus,observation['stimulus_times'][0])
                for actual,declared in [*zip(measured,study['soma_features']),(decision,study['comparator_features'])]:
                    require(set(actual)==set(declared) and all(actual[k]==declared[k] if isinstance(actual[k],(bool,int)) else
                        equal(actual[k],declared[k]) for k in actual),'passive_features_not_actual_samples')
                if not controls:
                    for name,change in (('false_comparator',lambda o:o['samples'][200].__setitem__('lt_potential',.1)),
                        ('false_source_history',lambda o:o['stimulus_times'].__setitem__(0,.01005))):
                        bad=copy.deepcopy(observation);change(bad)
                        try:native_samples(primary,bad)
                        except RuntimeError as error:controls.append({'name':name,'rejected':True,'reason':str(error)})
                        else:raise RuntimeError('passive_mutation_not_rejected:'+name)
                    bad=copy.deepcopy(before)
                    next(n for n in bad['model']['nodes'] if n['path']=='$.Soma1.ExcChannel')['parameters']['Capacity']['data']['value']=struct.pack('>d',2*capacity).hex()
                    bad['sha256']=canonical(bad['model'])
                    try:receiver(bad,study['receiver_reference'],length,capacity,canonical)
                    except RuntimeError as error:controls.append({'name':'resigned_wrong_capacity','rejected':True,'reason':str(error)})
                    else:raise RuntimeError('passive_mutation_not_rejected:resigned_wrong_capacity')
                usable=not observation['spike_times'] and all(r['delay_map_eligible'] for r in measured)
                checked.append({'id':case,'length':length,'capacity_f':capacity,'soma':measured,'comparator':decision,
                    'nonspiking':not observation['spike_times'],'delay_map_eligible':usable,'primary_csv_sha256':sha(primary),
                    'receiver_sha256':before['sha256'],'comparison_tolerance_s':config['receiver_references'][suffix]['fixed_comparison_tolerance_s']})
        for row in checked:
            short=next(r for r in checked if r['capacity_f']==row['capacity_f'] and r['length']==1)
            require(short['delay_map_eligible'],'passive_short_reference_not_usable')
            row['measured_extra_peak_delay_s']=None if not row['delay_map_eligible'] else row['soma'][0]['peak_delay_from_source_s']-short['soma'][0]['peak_delay_from_source_s']
        require(source_closure(source)==runtime['source_closure'],'passive_analysis_changed_sdk')
        result.update(analysis_complete=True,native_cases=native_count,audited_scope_cases=36,
            input_protocol_id=input_protocol_id,scope_protocol_id=contract['protocol_id'],
            input_manifest_sha256=pointer['manifest']['sha256'],rows=checked,mutation_controls=controls,
            channel_layout_rejections=rejections,legacy_regression_cases=6,feature_boundary_checks=feature_checks,
            source_windows=20,all_actual_samples_checked=600020,comparison_tolerances_unchanged=True,
            scope='Measured single-pulse passive-cable stencil; not training, burst-wave assignment or classifier evaluation. Missing/clipped peaks are retained, without extrapolating a delay.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'conditions':len(result.get('rows',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
