"""Independently audit the complete first M4 training, calibration and frozen evaluation."""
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
import socket
import struct
import sys
import traceback
import zlib

FIELDS=['tick','time','source',*[f'path{i}' for i in range(1,5)],*[f'soma{i}' for i in range(1,5)],
    'lt_input','lt_decision','lt_output','neuron_output']
def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def equal(a,b):return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=32*sys.float_info.epsilon*max(1.,abs(a),abs(b))
def after(a,b):return a>b and not equal(a,b)

def snapshot_threshold(identity):
    nodes=[n for n in identity['model']['nodes'] if n['path']=='$.LTZone']
    require(len(nodes)==1,'canonical_threshold_node_not_unique')
    parameter=nodes[0]['parameters']['Threshold'];data=parameter['data']
    require(parameter['binding'] is False and data['type']=='binary64' and len(data['value'])==16,
        'canonical_threshold_not_explicit_binary64')
    value=struct.unpack('>d',bytes.fromhex(data['value']))[0]
    require(math.isfinite(value),'canonical_threshold_not_finite');return value

def protected_receiver(identity):
    value=copy.deepcopy(identity['model']);found=0
    for node in value['nodes']:
        if node['path']=='$.LTZone':del node['parameters']['Threshold'];found+=1
    require(found==1,'canonical_protected_threshold_node_not_unique');return value

def window_threshold_record(record,physical,calibration,allow):
    actual=snapshot_threshold(physical['receiver_model_identity'])
    if actual==record['threshold']:return record,None
    journal=[r for r in calibration['external_observation_index'] if r['id']==record['id']]
    edit=calibration['threshold_edit']
    require(allow and record['id']=='cal16' and record['phase']=='Characterization' and actual==1. and
        len(journal)==1 and journal[0]['purpose']=='Characterization' and journal[0]['threshold']==actual and
        record['threshold']==calibration['proposed_threshold']==calibration['expected_current_threshold'] and
        physical['receiver_model_identity']==edit['before'] and snapshot_threshold(edit['after'])==record['threshold'] and
        protected_receiver(edit['before'])==protected_receiver(edit['after']),
        'canonical_window_threshold_index_disagrees_with_snapshot')
    return dict(record,threshold=actual),{'id':record['id'],'recorded_post_finish_threshold':record['threshold'],
        'observed_threshold':actual,'physical_evidence_sha256':record['physical']['raw_sha256'],
        'observation_sha256':journal[0]['observation_sha256'],
        'scope':'one known original index label; actual physical snapshot and pre-edit controller journal agree; primary data unchanged'}

def payload(folder,record):
    require(isinstance(record['path'],str) and Path(record['path']).name==record['path'],'canonical_artifact_path')
    stored=(folder/record['path']).read_bytes()
    require(len(stored)==record['stored_bytes'] and sha(stored)==record['stored_sha256'] and
        type(record['raw_bytes']) is int and 0<=record['raw_bytes']<=512*1024**2,'canonical_stored_artifact_changed')
    if record['encoding']=='identity':raw=stored
    else:
        require(record['encoding']=='qt-qcompress-zlib-v1' and len(stored)>4 and
            int.from_bytes(stored[:4],'big')==record['raw_bytes'],'canonical_compression_header_changed')
        stream=zlib.decompressobj();raw=stream.decompress(stored[4:],record['raw_bytes']+1)
        require(len(raw)==record['raw_bytes'] and stream.eof and not stream.unused_data and not stream.unconsumed_tail,
            'canonical_compression_incomplete_or_extra_stream')
    require(len(raw)==record['raw_bytes'] and sha(raw)==record['raw_sha256'],'canonical_raw_artifact_changed');return raw

def trace(raw,row,begin):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''));require(reader.fieldnames==FIELDS,'canonical_trace_columns')
    rows=[];fronts={k:[] for k in ['source',*[f'path{i}' for i in range(1,5)],'lt_output','neuron_output']};high={k:False for k in fronts}
    for tick,item in enumerate(reader):
        require(set(item)==set(FIELDS) and item['tick']==str(tick),'canonical_nonconsecutive_trace_tick')
        value={k:float(v) for k,v in item.items()};require(all(math.isfinite(v) for v in value.values()) and
            abs(value['time']-begin-tick/20000)<=1e-10,'canonical_nonfinite_trace_or_clock')
        for k in fronts:
            require(value[k] in (0.,1.),'canonical_nonbinary_event_signal')
            if value[k]==1. and not high[k]:fronts[k].append(tick)
            high[k]=value[k]==1.
        rows.append(value)
    require(len(rows)==30001 and fronts['source']==row['expected_source_ticks'] and not high['source'],
        'canonical_source_or_window_incomplete')
    return rows,fronts

def recognition(raw,observation,row,canonical):
    o=observation;require(o['kind']=='native_recognition_trial' and o['schema_version']==2 and o['armed'] is True and
        o['complete'] is True and o['valid'] is True and o['reason']=='window_closed' and o['censored'] is False and
        o['frequency_hz']==20000 and o['maximum_samples']==30001 and o['reset_policy']=='reset_per_trial' and
        o['pattern_isi']==row['isi_s'] and o['pattern_hash']==canonical(row['isi_s']) and o['model_before']==o['model_after'] and
        o['sample_id']==row['id'] and o['label']==('target' if row['role']=='target' else 'foil') and
        equal(o['end'],o['begin']+1.5) and equal(o['closed_at'],o['end']),'canonical_native_recognition_scope')
    rows,fronts=trace(raw,row,o['begin']);require(len(o['samples'])==30001,'canonical_native_sample_count')
    collected={k:[] for k in ('stimulus_history','spike_history')};watermarks={k:None for k in collected}
    for native,sample in zip(o['samples'],rows):
        require(native['time']==sample['time'] and native['stimulus']==sample['source'] and native['lt_output']==sample['lt_output'] and
            native['lt_potential']==sample['lt_decision'] and native['soma']==[sample[f'soma{i}'] for i in range(1,5)],
            'canonical_native_observation_does_not_match_raw')
        for key in collected:
            previous=None
            for t in native[key]:
                require(math.isfinite(t) and not after(o['begin'],t) and not after(t,sample['time']) and
                    (previous is None or t>previous),'canonical_invalid_event_history')
                if watermarks[key] is None or t>watermarks[key]:collected[key].append(t)
                previous=t
            if previous is not None and (watermarks[key] is None or previous>watermarks[key]):watermarks[key]=previous
    for history,events,key in (('stimulus_history','stimulus_times','source'),('spike_history','spike_times','lt_output')):
        require(collected[history]==o[events] and len(o[events])==len(fronts[key]) and
            all(equal(t,o['begin']+tick/20000) for t,tick in zip(o[events],fronts[key])),
            'canonical_event_history_not_actual_output_fronts')
    anchor=o['stimulus_times'][-1];inside=[t for t in o['spike_times'] if not after(anchor,t) and not after(t,o['end'])]
    outside=[t for t in o['spike_times'] if after(anchor,t) or after(t,o['end'])]
    target=row['role']=='target';hit=bool(inside) if target else bool(o['spike_times'])
    return {'target':target,'hit':hit,'target_outside_spikes':len(outside) if target else 0,'spikes':len(o['spike_times']),
        'begin':o['begin'],'end':o['end'],'source_front_ticks':fronts['source'],
        'terminal_event_counts':[len(fronts[f'path{i}']) for i in range(1,5)],
        'maximum_inside':max(r['lt_decision'] for r in rows if not after(anchor,r['time'])),
        'maximum_outside':max(r['lt_decision'] for r in rows if after(anchor,r['time'])),
        'maximum_full':max(r['lt_decision'] for r in rows)},rows

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','gate-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','gate-helper-sha256'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--training-audit',type=Path)
    parser.add_argument('--training-audit-sha256')
    parser.add_argument('--correct-characterization-boundary-threshold',action='store_true')
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256 and sha(args.gate_helper.read_bytes())==args.gate_helper_sha256,
        'canonical_analysis_dependency_changed')
    adapter=module(args.archive_adapter,'canonical_archive');helper=module(args.gate_helper,'canonical_gate')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_canonical_audit_required');output.mkdir(parents=True)
    result={'kind':'axone_canonical_study_analysis','schema_version':1,'analysis_complete':False,'model_executed':False,
        'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        gate,contract,pointer=helper.native_gate(data,args.gate_pointer,2,adapter,args)
        require(contract['kind']=='axone_canonical_pilot_contract' and contract['protocol_id']=='P4-P6-canonical-pilot-v1','canonical_contract_changed')
        if args.correct_characterization_boundary_threshold:
            require(pointer['manifest']['sha256']=='e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02',
                'canonical_threshold_label_correction_requires_exact_original_native_manifest')
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner import native_evidence as auditor
        require(source_closure(source)==runtime['source_closure'],'canonical_sdk_changed')
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            require(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'canonical_declared_source_changed')
        folder=gate/'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128';study=read(folder/'study.json')
        require(study['complete'] is True and study['classification_evaluated'] is False and study['independent_test_windows']==257 and
            study['historical_windows']==8 and study['training_attestation_transferred'] is False and
            study['logger_system_mask']==4294967291 and study['logger_debug_enabled'] is True,'canonical_native_study_incomplete')
        records=study['artifacts'];by_name={r['path']:r for r in records}
        require(len(by_name)==len(records) and {p.name for p in folder.iterdir()}=={'study.json',*by_name},'canonical_artifact_inventory')
        # Every declared payload is validated, including archives not used for classification.
        for record in records:payload(folder,record)
        def raw(name):
            path=name if name in by_name else name+'.zlib';require(path in by_name,'canonical_primary_missing');return payload(folder,by_name[path])
        def document(name):return json.loads(raw(name))
        config=document('condition.json');corpus=read(source/config['corpus_workspace_path']);target=corpus['target']
        require(raw('condition.json')==(source/contract['condition_workspace_path']).read_bytes() and
            sha((source/config['corpus_workspace_path']).read_bytes())==config['corpus_sha256'],'canonical_condition_or_corpus_changed')
        for key,expected in (('independent_Test',[target,*corpus['independent_test_foils']]),
            ('historical_matrix',corpus['historical_matrix']),('cold_target_replay',[target])):
            actual=[r for r in study['index'] if r['phase']==key]
            require([r['corpus_id'] for r in actual]==[r['id'] for r in expected] and
                [r['role'] for r in actual]==[r['role'] for r in expected],'canonical_evaluation_sample_inventory_or_labels')
        require(len({r['id'] for r in study['index']})==len(study['index']),'canonical_repeated_window_id')
        learned=document('learned-archive.json');evaluation=document('evaluation-archive.json')
        for archive in (learned,evaluation):
            unsigned=dict(archive);digest=unsigned.pop('sha256')
            require(archive['kind']=='axone_network_archive' and archive['schema_version']==1 and
                archive['training_attested'] is False and archive['dynamic_checkpoint'] is False and
                archive['lineage_role']=='external_reference_only' and digest==canonical(unsigned) and
                archive['lineage']['training_report_sha256']==sha(raw('training.json')),'canonical_archive_or_lineage_changed')
        require(learned['physical_identity']['tree_sha256']==evaluation['physical_identity']['tree_sha256'],
            'canonical_calibration_changed_axon')
        train=[r for r in study['index'] if r['phase']=='Train'];training=document('training.json');projected=output/'training-primary';projected.mkdir()
        physical_negative=False
        for i,record in enumerate(train):
            require(record['id']==f'train{i}','canonical_train_order');value=json.loads(payload(folder,record['evidence']));primary=payload(folder,record['trace'])
            rows,_=trace(primary,target,0.);physical_negative=not(value['packet_preserved'] and value['evidence']['observation']['valid'])
            value['kind']='axone_managed_native_probe'
            with (projected/f'probe{i}.json').open('x',encoding='utf-8') as stream:json.dump(value,stream)
            with (projected/f'probe{i}.csv').open('x',encoding='utf-8',newline='') as stream:
                fields=[k for k in FIELDS if k not in ('lt_decision','lt_output')];writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
                writer.writerows({k:(int(r[k]) if k=='tick' else r[k]) for k in fields} for r in rows)
        projected_report=dict(training,pilot_case_id=config['id'],receiver_channel_capacity_f=25e-12,
            physical_negative_observation=physical_negative,saved_trials=len(train))
        with (projected/'attempt.json').open('x',encoding='utf-8') as stream:json.dump(projected_report,stream)
        original_training_audit=source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalTraining.py'
        training_audit_path=original_training_audit
        if args.training_audit is not None:
            require(args.training_audit_sha256 is not None and sha(args.training_audit.read_bytes())==args.training_audit_sha256,
                'canonical_training_audit_override_changed')
            original=original_training_audit.read_bytes().replace(b'\r\n',b'\n')
            corrected=original.replace(b'absolute,relative,sync=tolerances',b'absolute,relative_tolerance,sync=tolerances').replace(
                b'absolute+relative*abs(target)',b'absolute+relative_tolerance*abs(target)')
            require(original!=corrected and corrected==args.training_audit.read_bytes().replace(b'\r\n',b'\n'),
                'canonical_training_audit_override_exceeds_name_shadowing_fix')
            training_audit_path=args.training_audit
            (output/'training-audit-producer.py').write_bytes(training_audit_path.read_bytes())
            result['training_audit_correction']={'source_sha256':sha(original_training_audit.read_bytes()),
                'used_sha256':args.training_audit_sha256,'scope':'only rename the numeric relative tolerance; preserve the relative peak helper and every acceptance check'}
        else:require(args.training_audit_sha256 is None,'canonical_training_audit_override_path_missing')
        training_audit=module(training_audit_path,'canonical_training_audit')
        comparison=output/'training-comparison';comparison.mkdir()
        training_result=training_audit.audit_case(projected,{'id':config['id'],'frequency_hz':20000,
            'historical_recipe':'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P2/historical-patterns/span25ms.json',
            'receiver':{'channel_capacity_f':25e-12}},source,comparison,auditor,canonical,
            (0.,.01,config['receiver_reference']['synchronization_tolerance_s']))
        expected_rows={r['id']:r for r in corpus['historical_matrix']+corpus['calibration_foils']+corpus['independent_test_foils']}
        counts={'TP':0,'FP':0,'FN':0,'TN':0,'target_trials_with_outside_spikes':0};historical=dict(counts);checked=[];calibration=[]
        cal=document('calibration.json');effective_index=[];threshold_corrections=[]
        frozen=None;previous_end=None;first_target=None;mutation_controls=[]
        for record in study['index']:
            if record['phase']=='Train':continue
            for key in ('trace','observation','physical'):
                require(by_name.get(record[key]['path'])==record[key],'canonical_window_uses_undeclared_artifact')
            row=expected_rows[record['corpus_id']];primary=payload(folder,record['trace']);observation=json.loads(payload(folder,record['observation']))
            measured,rows=recognition(primary,observation,row,canonical);physical=json.loads(payload(folder,record['physical']))
            identity=physical['identity']
            for key,digest in (('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
                typed=physical[key];after_identity=physical[key+'_after']
                require(typed==after_identity and typed['valid'] is True and canonical(typed['model'])==typed['sha256']==identity[digest],
                    'canonical_frozen_window_physics_changed')
            require(canonical(identity)==observation['model_before'],'canonical_physical_observation_revision_mismatch')
            raw_record=record;record,correction=window_threshold_record(record,physical,cal,args.correct_characterization_boundary_threshold)
            effective_index.append(record)
            if correction is not None:
                threshold_corrections.append(correction)
                for name,mutate in (('boundary_wrong_index_value',lambda r:r.__setitem__('threshold',r['threshold']+.001)),
                    ('boundary_wrong_window',lambda r:r.__setitem__('id','cal15'))):
                    changed=copy.deepcopy(raw_record);mutate(changed)
                    try:window_threshold_record(changed,physical,cal,True)
                    except RuntimeError as error:mutation_controls.append({'name':name,'rejected':True,'reason':str(error)})
                    else:raise RuntimeError('canonical_boundary_mutation_not_rejected:'+name)
            if record['phase'] in ('Characterization','Candidate','Confirmation'):
                calibration.append(dict(measured,purpose=record['phase'],threshold=record['threshold'],id=record['id']))
            else:
                current=(identity['tree_sha256'],identity['receiver_sha256'],record['threshold'])
                if frozen is None:frozen=current
                require(current==frozen and record['threshold']==study['evaluation_threshold'],'canonical_test_adapted_model')
                if record['phase']=='cold_target_replay':require(first_target==primary,'canonical_target_replay_not_bitwise_equal')
                else:
                    require((previous_end is None and observation['begin']==0.) or
                        (previous_end is not None and equal(observation['begin'],previous_end+1/20000)),'canonical_test_clock_order')
                    previous_end=observation['end']
                    target_counts=counts if record['phase']=='independent_Test' else historical
                    key=('TP' if measured['hit'] else 'FN') if measured['target'] else ('FP' if measured['hit'] else 'TN');target_counts[key]+=1
                    target_counts['target_trials_with_outside_spikes']+=int(measured['target_outside_spikes']>0)
                    if first_target is None:first_target=primary
            if not mutation_controls:
                for name,edit in (('false_spike_history',lambda o:o['spike_times'].append(o['begin']+.2)),
                    ('false_comparator',lambda o:o['samples'][200].__setitem__('lt_potential',o['samples'][200]['lt_potential']+.01))):
                    changed=copy.deepcopy(observation);edit(changed)
                    try:recognition(primary,changed,row,canonical)
                    except RuntimeError as error:mutation_controls.append({'name':name,'rejected':True,'reason':str(error)})
                    else:raise RuntimeError('canonical_mutation_not_rejected:'+name)
            checked.append(dict(measured,id=record['id'],phase=record['phase'],trace_sha256=record['trace']['raw_sha256'],
                observed_threshold=record['threshold'],recorded_index_threshold=raw_record['threshold'],
                physical_source_alias_of_target=(row['role']!='target' and row['expected_source_ticks']==target['expected_source_ticks'])))
        require(not args.correct_characterization_boundary_threshold or
            (len(threshold_corrections)==1 and threshold_corrections[0]['id']=='cal16'),
            'canonical_expected_single_boundary_label_correction_missing')
        require(counts['TP']+counts['FN']==1 and counts['FP']+counts['TN']==256 and
            sum(historical[k] for k in ('TP','FP','FN','TN'))==8,'canonical_evaluation_count_mismatch')
        characterization=[r for r in calibration if r['purpose']=='Characterization']
        require(len(characterization)==17 and all(r['spikes']==0 and r['threshold']==1. for r in characterization),
            'canonical_nonspiking_characterization_incomplete')
        target_measure=next(r for r in characterization if r['target']);foil_max=max(r['maximum_full'] for r in characterization if not r['target'])
        proposal=cal['proposal'];require(proposal['target_minimum_inside']==target_measure['maximum_inside'] and
            proposal['foil_maximum_full']==foil_max and proposal['target_maximum_outside']==target_measure['maximum_outside'],
            'canonical_threshold_proposal_not_actual_comparator')
        require(cal['calibration_complete']==study['calibration_complete'] and cal['completed_observations']==len(calibration)==study['calibration_presentations'],
            'canonical_calibration_count_or_claim')
        require(cal['expected_current_threshold']==study['evaluation_threshold'],'canonical_threshold_changed_after_calibration')
        calibration_records=[r for r in effective_index if r['phase'] in ('Characterization','Candidate','Confirmation')]
        require([r['id'] for r in calibration_records]==[r['id'] for r in cal['external_observation_index']],
            'canonical_external_calibration_journal_order')
        for record,journal in zip(calibration_records,cal['external_observation_index']):
            require(journal['observation_sha256']==canonical(json.loads(payload(folder,record['observation']))) and
                journal['purpose']==record['phase'] and journal['threshold']==record['threshold'],
                'canonical_external_calibration_journal_changed')
        for phase in ('Candidate','Confirmation'):
            observed=[r for r in calibration if r['purpose']==phase]
            if observed:require(len(observed)==17,'canonical_partial_calibration_phase')
            records_in_phase=[r for r in study['index'] if r['phase']==phase]
            if records_in_phase:require([r['corpus_id'] for r in records_in_phase]==
                [r['id'] for r in [target,*corpus['calibration_foils']]],'canonical_calibration_matrix_order')
            if observed:
                met=all((r['hit'] and not r['target_outside_spikes']) if r['target'] else not r['hit'] for r in observed)
                assessment=cal['candidate_assessment' if phase=='Candidate' else 'fresh_confirmation_assessment']
                require(assessment['criterion_met']==met,'canonical_calibration_assessment_not_actual_spikes')
            if phase=='Confirmation' and cal['calibration_complete']:
                require(all((r['hit'] and not r['target_outside_spikes']) if r['target'] else not r['hit'] for r in observed),
                    'canonical_confirmation_not_actual_spikes')
        lower=max(1e-9,foil_max,target_measure['maximum_outside']);upper=min(1.,target_measure['maximum_inside'])
        require(proposal['lower_bound']==lower and proposal['upper_bound']==upper,'canonical_measured_threshold_bracket_changed')
        def permitted_threshold(value):
            return math.isfinite(value) and 1e-9<=value<=1. and value>foil_max and value>target_measure['maximum_outside'] and value<target_measure['maximum_inside']
        proposed=next((value for value in ((lower+upper)/2,1e-9,1.) if permitted_threshold(value)),None)
        require(proposed==proposal['threshold'],'canonical_threshold_proposal_algorithm_changed')
        if proposed is None:
            require(cal['state']=='NoMeasuredGap' and cal['calibration_complete'] is False and len(calibration)==17 and
                study['evaluation_threshold']==1.,'canonical_no_gap_outcome_changed')
        else:
            threshold=proposal['threshold'];require(permitted_threshold(threshold) and study['evaluation_threshold']==threshold,
                'canonical_applied_threshold_not_predeclared_gap')
        require(source_closure(source)==runtime['source_closure'],'canonical_audit_changed_sdk')
        result.update(analysis_complete=True,input_manifest_sha256=pointer['manifest']['sha256'],training=training_result,
            capture_threshold_index_corrections=threshold_corrections,original_study_sha256=sha((folder/'study.json').read_bytes()),
            calibration_state=cal['state'],calibration_complete=cal['calibration_complete'],independent_counts=counts,historical_counts=historical,
            classifier_accepted_before_test=(training_result['exact'] and cal['calibration_complete']),
            checked_windows=checked,mutation_controls=mutation_controls,cold_target_replay_all_samples_equal=True,
            scope='One M4 initial training; calibration and frozen nominal target plus 256 novel foils. Target variability and full paired matrix remain open.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'independent_counts':result.get('independent_counts'),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
