"""Audit real training, the declared trainer removal, passive archives and every replay sample."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import importlib.util
import json
import math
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
def module(path,digest,name):
    require(sha(path)==digest,'learned_replay_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def passive_readout(path,isi,canonical,helper,audit_identity,archive_nodes):
    value=read(path);identity=value['identity'];stimulus=value['stimulus']
    require(value['kind']=='axone_native_readout_check' and value['schema_version']==1 and value['capture_complete'] is True and
        value['samples']==601 and value['reasons']==[] and value['training_performed'] is False and
        value['training_certificate_created'] is False and value['recognition_verdict'] is None,'learned_passive_stage_claim')
    for label,prefix in (('tree','$.Axon'),('receiver','$.Neuron')):
        typed=value[label+'_model_identity'];nodes=audit_identity(typed);audit_identity(value[label+'_model_identity_after'])
        require(typed==value[label+'_model_identity_after'] and typed['sha256']==identity[label+'_sha256'],'learned_passive_frozen_physics')
        # Compare all typed nodes/parameters/classes with the whole archived
        # network. Boundary links and past object identity retain native scope.
        for relative,node in nodes.items():
            whole=archive_nodes[prefix+relative[1:]];projected=copy.deepcopy(whole);projected['path']=relative
            require(projected==node,'learned_readout_nodes_differ_from_whole_package')
    require(identity['frequency_hz']==2000 and identity['root_order']==['DatasetMatrix','Axon','Neuron'] and len(identity['paths'])==2,
        'learned_passive_root_scope')
    require(stimulus['source_isi_s']==isi and stimulus['source_event_count']==len(isi) and stimulus['path_count']==2 and
        stimulus['frequency_hz']==2000 and stimulus['end_tick']==600 and stimulus['amplitude']==1. and stimulus['pulse_width_s']==.001 and
        stimulus['output_event_threshold']==.5 and stimulus['begin_s']==0. and stimulus['end_s']==.3,'learned_readout_stimulus')
    columns=['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output'];rows=[]
    with path.with_suffix('.csv').open(encoding='utf-8',newline='') as stream:
        reader=csv.DictReader(stream);require(reader.fieldnames==columns,'learned_readout_columns')
        for tick,row in enumerate(reader):
            require(None not in row and all(v is not None for v in row.values()),'learned_readout_partial_row')
            values={k:float(v) for k,v in row.items()};require(all(math.isfinite(v) for v in values.values()) and
                values['tick']==tick and abs(values['time']-tick/2000)<=1e-12,'learned_readout_clock_or_numbers');rows.append(values)
    require(len(rows)==601 and set(r['source'] for r in rows)=={0.,1.},'learned_readout_incomplete_source')
    source=helper.events([r['source'] for r in rows],.5);elapsed=0.;ticks=[]
    for interval in isi:elapsed+=interval;ticks.append(round(elapsed*2000))
    require(source==value['source_events'] and [e['onset_tick'] for e in source]==ticks and
        all(e['end_tick']-e['onset_tick']==2 and not e['right_censored'] and e['peak']==1. for e in source),'learned_source_not_actual')
    terminal=[helper.events([r[key] for r in rows],.5) for key in ('path1','path2')]
    neuron=helper.events([r['neuron_output'] for r in rows],.5)
    require(terminal==value['terminal_events'] and neuron==value['neuron_events'],'learned_reported_output_events_not_actual')
    return {'case':path.parent.name,'artifact':path.stem,'csv_sha256':sha(path.with_suffix('.csv')),'metadata_sha256':sha(path),
        'samples':601,'source_event_count':len(source),'terminal_counts':[len(events) for events in terminal],
        'terminal_event_deficits':[len(source)-len(events) for events in terminal],
        'right_censored_terminal_events':[sum(e['right_censored'] for e in events) for events in terminal],
        'neuron_event_count':len(neuron),'models':{label:identity[label+'_sha256'] for label in ('tree','receiver')}}

def package(path,report_sha,canonical,audit_snapshot,images,classes,isi=(.01,.08),threshold=1.):
    value=read(path);expected={'kind','schema_version','dynamic_checkpoint','training_attested','lineage_role','lineage',
        'graph','class_definitions','image_definitions_sha256','bindings','physical_identity','sha256'}
    require(set(value)==expected and value['kind']=='axone_network_archive' and value['schema_version']==1 and
        value['dynamic_checkpoint'] is False and value['training_attested'] is False and value['lineage_role']=='external_reference_only' and
        value['lineage']=={'run_id':'managed_physical_attempt','training_report_sha256':report_sha} and
        value['sha256']==canonical({k:v for k,v in value.items() if k!='sha256'}),'learned_archive_schema_or_lineage')
    nodes=audit_snapshot(value['graph']);definitions=images(value['class_definitions'])
    require(value['image_definitions_sha256']==canonical(definitions) and classes(nodes)<=set(definitions),'learned_archive_image_closure')
    declared=set()
    for item in value['class_definitions']:
        require(set(item['dependencies'])<=declared and item['snapshot']['component_class']==
            (item['name'] if item['kind']=='native_required' else item['base_class']),'learned_archive_image_order_or_base');declared.add(item['name'])
    require(nodes['$']['child_order']==['DatasetMatrix','Axon','Neuron'] and nodes['$']['class']=='NModel' and
        nodes['$']['frequency_hz']=='2000' and not any(p=='$.Trainer' or p.startswith('$.Trainer.') for p in nodes),'learned_archive_active_controller')
    require(value['bindings']=={'dataset':'DatasetMatrix','tree':'Axon','receiver':'Neuron','paths':[
        {'id':'axon_first','port':'first','membrane':'Dendrite1_1','soma':'Soma1'},
        {'id':'axon_last','port':'last','membrane':'Dendrite2_1','soma':'Soma2'}]},'learned_archive_path_bindings')
    def number(path,name,expected):
        require(nodes[path]['parameters'][name]['data']=={'type':'binary64','value':struct.pack('>d',expected).hex()},
            'learned_declared_physics_changed:'+path+':'+name)
    matrix=nodes['$.DatasetMatrix']['parameters']['MatrixData']['data']
    require(matrix=={'type':'binary64_matrix','rows':str(len(isi)),'columns':'1',
        'value':[[struct.pack('>d',gap).hex()] for gap in isi]},'learned_package_source_pattern')
    for key,expected in (('Amplitude',1.),('PulseLength',.001),('Frequency',0.),('Delay',0.),('FrequencyDeviation',0.)):
        number('$.DatasetMatrix.Generator1',key,expected)
    for section,count in (('Stem',1),('First',3),('Last',3)):
        for i in range(1,count+1):
            prefix=f'$.Axon.{section}.Segment{i}'
            for channel in ('ExcChannel','InhChannel'):number(prefix+'.Soma.'+channel,'Capacity',1e-9)
            number(prefix+'.LTZone','TimeConstant',.00144)
    for i in (1,2):
        for membrane in (f'$.Neuron.Soma{i}',f'$.Neuron.Dendrite{i}_1'):
            for channel in ('ExcChannel','InhChannel'):number(membrane+'.'+channel,'Capacity',1e-9)
            number(membrane,'FeedbackGain',2.)
        number(f'$.Neuron.Dendrite{i}_1.ExcSynapse1','Resistance',86e6)
    number('$.Neuron.LTZone','Threshold',threshold)
    return value,nodes

def audit_transition(folder,exact,canonical,audit_identity,audit_snapshot,images,classes):
    value=read(folder/'transition.json');report_sha=sha(folder/'attempt.json')
    require(value['kind']=='axone_training_to_passive_transition' and value['schema_version']==1 and
        value['training_complete_before_detach']==exact and value['training_report_sha256']==report_sha and
        value['native_physical_objects_retained'] is True and value['restored_training_certificate'] is False and
        value['classification_evaluated'] is False,'learned_transition_claim')
    before=value['training_physical_identity'];after=value['passive_physical_identity'];expected=copy.deepcopy(before)
    require(before['root_order']==['DatasetMatrix','Axon','Neuron','Trainer'] and after['root_order']==['DatasetMatrix','Axon','Neuron'],
        'learned_transition_order')
    expected['root_order']=after['root_order'];require(expected==after,'learned_transition_changed_declared_physics')
    original=value['training_full_identity'];passive=value['passive_full_identity'];old_nodes=audit_identity(original);audit_identity(passive)
    require('$.Trainer' in old_nodes and not any(p.startswith('$.Trainer.') for p in old_nodes),'learned_trainer_is_not_a_leaf')
    model=copy.deepcopy(original['model']);model['nodes']=[n for n in model['nodes'] if n['path']!='$.Trainer']
    root=next(n for n in model['nodes'] if n['path']=='$');require(root['child_order']==before['root_order'],'learned_full_root_order')
    root['child_order']=[n for n in root['child_order'] if n!='Trainer'];model['caches']=[c for c in model['caches'] if c['path']!='$.Trainer']
    require(model==passive['model'],'learned_full_graph_changed_beyond_trainer_removal')
    archive,nodes=package(folder/'archive.json',report_sha,canonical,audit_snapshot,images,classes)
    require(archive['physical_identity']==after and archive['graph']['identity']==passive and archive['sha256']==value['archive_sha256'],
        'learned_archive_not_bound_to_transition')
    report=read(folder/'attempt.json');require(report['training_complete']==exact,'learned_report_status_was_promoted')
    last=read(folder/f"probe{report['actual_presentations']-1}.json")
    require(canonical(before)==last['evidence']['prepared']['base_model_revision'] and
        last['identity']==before and {key:before[key] for key in ('tree_sha256','receiver_sha256')}==
        {key:after[key] for key in ('tree_sha256','receiver_sha256')},'learned_transition_not_last_trained_physics')
    return archive,nodes,report_sha

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','auditor','managed-helper','readout-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','auditor-sha256','managed-helper-sha256','readout-helper-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'learned_archive_seal');data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_learned_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_learned_readout_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'classification':False,'full_P6_accepted':False,'producer_sha256':sha(Path(__file__)),'training_rows':[],'readout_rows':[]}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status'];require(status['role']=='native' and status['validity']=='valid' and
            status['native_checks_passed'] is True and status['process_closure']=='bound_windows_job_closed' and
            status['process_evidence']['runtime_provenance']=='loaded_files_captured' and status['process_evidence']['cooperative_capture']=='completed',
            'full_captured_learned_replay_gate_required')
        gate=data/pointer['attempt_relative'];runtime=read(gate/'runtime.json');contract=read(gate/'source-protocol.json');verdict=read(gate/'result.json')
        counts={'axone_learned_readout_contract':58,'axone_threshold_calibration_contract':63}
        require(contract['kind'] in counts and verdict['expected_cases']==len(contract['expected_test_ids'])==counts[contract['kind']],
            'learned_full_inventory')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_identity,audit_snapshot,_classes
        from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
        require(source_closure(source)==runtime['source_closure'],'learned_sdk_changed')
        auditor=module(args.auditor,args.auditor_sha256,'learned_primary_auditor')
        managed=module(args.managed_helper,args.managed_helper_sha256,'learned_managed_audit')
        readout=module(args.readout_helper,args.readout_helper_sha256,'learned_passive_audit')
        folder=gate/'native-gate/native/AxoneManagedTraining'
        for name in ('CompleteAttemptKeepsFullPacketsAndSeparatesFreshVerification','MinimumBudgetPreservesCompleteFreshNegativePassWithoutEditing',
            'AlreadyAlignedEngineeringGraphNeedsFreshPassAndLosesCertificateAfterMutation','ResistanceSearchRetainsOneSynapseAndFixedReference'):
            result['training_rows'].append(managed.audit_attempt(folder/name,output,auditor,canonical))
        transitions=[]
        for name in ('ManagedExactSurvivesDetachAndSameStorageReplay','BudgetExhaustedRemainsDiagnosticAfterDetach',
            'FreshProcessReplaysLearnedPhysicsWithThreeSourceEvents'):
            negative=name.startswith('BudgetExhausted');alias='MinimumBudgetPreservesCompleteFreshNegativePassWithoutEditing' if negative else 'CompleteAttemptKeepsFullPacketsAndSeparatesFreshVerification'
            # Use a case-specific output directory because the reference recipe
            # alias is deliberately shared, while every actual trial is distinct.
            case_output=output/name;case_output.mkdir();training=managed.audit_attempt(folder/name,case_output,auditor,canonical,fixture_name=alias)
            training['actual_fixture']=name;result['training_rows'].append(training)
            archive,nodes,report_sha=audit_transition(folder/name,not negative,canonical,audit_identity,audit_snapshot,_images,_classes)
            case_folder=folder/name;row={'case':name,'training_report_sha256':report_sha,'archive_sha256':archive['sha256'],'exact_before_detach':not negative}
            def captured(stem,isi,actual_nodes=nodes):
                record=passive_readout(case_folder/(stem+'.json'),isi,canonical,readout,audit_identity,actual_nodes)
                require(record['models']=={label:archive['physical_identity'][label+'_sha256'] for label in ('tree','receiver')},'learned_readout_not_original_physics')
                result['readout_rows'].append(record);return record
            if name.startswith('ManagedExact'):
                before=captured('target_before_import',[.01,.08]);captured('prefix',[.01]);after=captured('target_after_import',[.01,.08])
                report=read(case_folder/'attempt.json');last=case_folder/f"probe{report['actual_presentations']-1}.csv"
                require(last.read_bytes()==(case_folder/'target_before_import.csv').read_bytes()==(case_folder/'target_after_import.csv').read_bytes(),
                    'learned_target_training_detach_replay_bytes_differ')
                check=read(case_folder/'roundtrip.json');require(check['kind']=='axone_learned_graph_roundtrip' and check['training_report_sha256']==report_sha and
                    check['archive_sha256']==archive['sha256'] and check['last_training_csv_sha256']==check['passive_target_csv_sha256']==
                    check['restored_target_csv_sha256']==before['csv_sha256']==after['csv_sha256'] and check['all_actual_samples_equal'] is True and
                    check['restored_training_certificate'] is False and check['classification_evaluated'] is False,'learned_roundtrip_claim')
                row['training_passive_and_replay_all_bytes_equal']=True
            elif negative:captured('diagnostic_target',[.01,.08])
            else:
                evaluation,eval_nodes=package(case_folder/'evaluation-archive.json',report_sha,canonical,audit_snapshot,_images,_classes,isi=(.01,.04,.08))
                require({k:v for k,v in nodes.items() if k!='$.DatasetMatrix'}=={k:v for k,v in eval_nodes.items() if k!='$.DatasetMatrix'},
                    'learned_new_packet_changed_nodes_outside_dataset')
                old_dataset=copy.deepcopy(nodes['$.DatasetMatrix']);new_dataset=copy.deepcopy(eval_nodes['$.DatasetMatrix'])
                for key in ('MatrixData','MaxSpikesPerFeature'):old_dataset['parameters'].pop(key);new_dataset['parameters'].pop(key)
                require(old_dataset==new_dataset,'learned_new_packet_changed_unrelated_dataset_parameters')
                captured('novel_packet',[.01,.04,.08],eval_nodes)
                require((case_folder/'evaluation-archive.json').read_bytes()==(case_folder/'child-input.json').read_bytes() and
                    (case_folder/'novel_packet.csv').read_bytes()==(case_folder/'child-expected.csv').read_bytes()==(case_folder/'child.csv').read_bytes(),
                    'learned_child_replay_package_or_bytes_differ')
                child=read(case_folder/'child-result.json');audit_identity(child['imported_identity'])
                parent_metadata=read(case_folder/'novel_packet.json')
                for label in ('tree','receiver'):
                    audit_identity(child[label+'_identity'])
                    require(child[label+'_identity']==parent_metadata[label+'_model_identity'],'learned_child_typed_physics_differ')
                require(child['kind']=='axone_network_fresh_process_replay' and child['complete'] is True and child['samples']==601 and
                    child['archive_sha256']==evaluation['sha256'] and child['csv_sha256']==sha(case_folder/'child.csv') and
                    child['imported_identity']==evaluation['graph']['identity'] and child['training_performed'] is False and
                    child['training_attested'] is False and child['missing_derived_images_before']>0 and child['pid']>0,'learned_child_claim')
                check=read(case_folder/'fresh-replay.json');require(check['kind']=='axone_learned_fresh_process_replay' and
                    check['training_report_sha256']==report_sha and check['training_archive_sha256']==archive['sha256'] and
                    check['evaluation_archive_sha256']==evaluation['sha256'] and check['parent_csv_sha256']==check['child_csv_sha256']==sha(case_folder/'child.csv') and
                    check['all_actual_samples_equal'] is True and check['training_complete_before_detach'] is True and
                    check['restored_training_certificate'] is False and check['classification_evaluated'] is False,'learned_fresh_replay_claim')
                row['fresh_process_all_bytes_equal']=True
            transitions.append(row)
        require(len(result['training_rows'])==7 and len(result['readout_rows'])==5,'learned_audit_inventory')
        require(source_closure(source)==runtime['source_closure'],'learned_analysis_changed_sdk')
        result.update(analysis_complete=True,transitions=transitions,input_manifest_sha256=pointer['manifest']['sha256'],source_commit=verdict['source_commit'],
            native_group_cases=counts[contract['kind']],shared_fresh_child_window_count=1,
            scope='Seven complete engineering training attempts, three independently bound trainer-removal transitions, five passive windows and one identical child window. Exact report-file lineage, full typed physical parameters and all replay bytes checked. Past pointers, private-image absence and process creation remain native assertion scope. No restored certificate, threshold calibration, classification or full P6 acceptance.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'training_attempts':len(result['training_rows']),'readout_windows':len(result['readout_rows']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
