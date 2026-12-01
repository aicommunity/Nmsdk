"""Independent whole-waveform checks for the single/joint/cold M4 transfer."""
from __future__ import annotations
import csv
import argparse
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import struct
import sys
import socket
import traceback
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_snapshot,audit_identity,_classes
from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images

COLUMNS=['tick','time','source','path1','path2','path3','path4','soma1','soma2','soma3','soma4','decision','output']

def need(value,reason):
    if not value:raise ValueError('arbor_transfer_audit_'+reason)

def events(values):
    result=[]
    for high,group in itertools.groupby(enumerate(values),lambda pair:pair[1]>.5):
        samples=list(group)
        if high:
            end=samples[-1][0]+1
            result.append({'onset_tick':samples[0][0],'end_tick':end,'peak':max(v for _,v in samples),'right_censored':end==len(values)})
    return result

def trace(raw,expected_ticks,frequency=20000,end_tick=30000):
    need(type(raw) is bytes and type(frequency) is int and frequency>0 and type(end_tick) is int and end_tick>0,'trace_arguments')
    reader=csv.reader(io.StringIO(raw.decode('utf-8'),newline=''));need(next(reader,None)==COLUMNS,'trace_columns')
    data={name:[] for name in COLUMNS}
    for tick,row in enumerate(reader):
        need(len(row)==len(COLUMNS) and row[0]==str(tick) and tick<=end_tick,'trace_row_inventory')
        values=[float(v) for v in row]
        need(all(math.isfinite(v) for v in values) and abs(values[1]-tick/frequency)<=1e-10,'trace_clock_or_nonfinite')
        for key,value in zip(COLUMNS,values):data[key].append(value)
    need(len(data['tick'])==end_tick+1,'trace_missing_samples')
    need(set(data['source'])=={0.,1.},'ordinary_source_amplitude')
    source_events=events(data['source'])
    need([v['onset_tick'] for v in source_events]==expected_ticks and all(not v['right_censored'] and
        v['peak']==1. and abs((v['end_tick']-v['onset_tick'])/frequency-.001)<=2/frequency for v in source_events),
        'actual_source_packet')
    return {'samples':end_tick+1,'signal_values':(end_tick+1)*11,'trace_sha256':hashlib.sha256(raw).hexdigest(),
        'source_events':source_events,'neuron_events':events(data['output']),
        'terminal_events':{name:events(data[name]) for name in ('path1','path2','path3','path4')}}

def traces(raws,expected_ticks,frequency=20000,end_tick=30000):
    need(len(raws)==3,'three_recordings_required')
    checked=[trace(raw,expected_ticks,frequency,end_tick) for raw in raws]
    need(raws[0]==raws[1]==raws[2],'waveform_difference')
    return checked

def archive(value,source_isi,legacy):
    need(value['kind']==('axone_network_archive' if legacy else 'axone_arbor_network_archive') and
        value['schema_version']==1 and value['dynamic_checkpoint'] is False and value['training_attested'] is False and
        value['lineage_role']=='external_reference_only' and
        value['sha256']==canonical({k:v for k,v in value.items() if k!='sha256'}),'archive_scope_or_digest')
    if not legacy:need(value['classifier_attested'] is False,'archive_classifier_attestation')
    nodes=audit_snapshot(value['graph']);definitions=_images(value['class_definitions'])
    need(value['image_definitions_sha256']==canonical(definitions) and _classes(nodes)<=set(definitions),'archive_image_closure')
    declared=set()
    for image in value['class_definitions']:
        need(set(image['dependencies'])<=declared and image['snapshot']['component_class']==
            (image['name'] if image['kind']=='native_required' else image['base_class']),'archive_image_order')
        declared.add(image['name'])
    bindings=value['bindings'];receivers=([{'id':'r1','receiver':bindings['receiver'],'paths':bindings['paths']}] if legacy else bindings['receivers'])
    need(len(receivers)==1 and receivers[0]['id']=='r1' and len(receivers[0]['paths'])==4 and
        nodes['$']['child_order']==[bindings['dataset'],bindings['tree'],receivers[0]['receiver']] and
        all(n['frequency_hz']=='20000' for n in nodes.values()),'archive_closed_M4_root_or_clock')
    generator='$.'+bindings['dataset']+'.Generator1';need(nodes[generator]['class']=='NPulseGeneratorTransit','archive_ordinary_generator')
    for name,value0 in (('Amplitude',1.),('PulseLength',.001),('Frequency',0.),('Delay',0.),('FrequencyDeviation',0.)):
        p=nodes[generator]['parameters'][name]
        need(p['binding'] is False and p['data']=={'type':'binary64','value':struct.pack('>d',value0).hex()},'archive_source_parameter:'+name)
    matrix=nodes['$.'+bindings['dataset']]['parameters']['MatrixData']
    need(matrix['binding'] is False and matrix['data']=={'type':'binary64_matrix','rows':'4','columns':'1',
         'value':[[struct.pack('>d',v).hex()] for v in source_isi]},'archive_exact_input_matrix')
    return nodes

def archives(learned,converted,report_raw,condition):
    archive(learned,condition['source_isi_s'],True);archive(converted,condition['source_isi_s'],False)
    need(learned['graph']==converted['graph'] and learned['class_definitions']==converted['class_definitions'] and
        learned['image_definitions_sha256']==converted['image_definitions_sha256'],'transferred_graph_or_images_changed')
    need(learned['lineage']==converted['lineage'] and learned['lineage']['training_report_sha256']==hashlib.sha256(report_raw).hexdigest(),
         'training_lineage_changed')
    old=learned['bindings'];new=converted['bindings']
    need(new['dataset']==old['dataset'] and new['tree']==old['tree'] and new['receivers']==[{
        'id':'r1','receiver':old['receiver'],'paths':[dict(p,source_endpoint='section_output') for p in old['paths']]}],
        'receiving_path_or_endpoint_changed')
    return {'parent_archive_sha256':learned['sha256'],'arbor_archive_sha256':converted['sha256'],
            'graph_identity_sha256':learned['graph']['identity']['sha256'],'image_definitions_sha256':learned['image_definitions_sha256']}

def observations(documents,checked,physical):
    need(len(documents)==len(checked)==3,'three_observations_required')
    for doc,frame in zip(documents,checked):
        for name,expected in (('tree',physical['tree_sha256']),('receiver',physical['receiver_sha256'])):
            before,after=doc[name+'_before'],doc[name+'_after'];audit_identity(before);audit_identity(after)
            need(before==after and before['sha256']==expected,'observed_'+name+'_changed')
        need(doc['source_events']==frame['source_events'] and doc['neuron_events']==frame['neuron_events'],'events_disagree_with_raw_samples')

def sandbox(value):
    need(value['kind']=='axone_arbor_sandbox_window' and value['schema_version']==1 and value['complete'] is True and
        value['samples']==value['maximum_samples']==30001 and value['working_context_unchanged'] is True and
        value['private_calculation_failed'] is False and abs(value['candidate_clock_s']-30001/20000)<=1e-10 and
        all(value[k] is False for k in ('training_attested','classification_attested','dynamic_checkpoint_restored')),
        'cold_private_window_or_working_context')

def producer_modules(source,seal):
    # Imports may already be cached when a parent SDK is inspected. Check the
    # actual loaded Python files, not only sys.path or the main reader's name.
    reader_root=Path(__file__).resolve().parents[3];paths=set()
    for module in list(sys.modules.values()):
        value=getattr(module,'__file__',None)
        if value:
            path=Path(value).resolve()
            if path.is_relative_to(reader_root):paths.add(path)
    checked=[]
    for path in sorted(paths):
        relative=path.relative_to(reader_root).as_posix();native=source/relative
        need(path.suffix=='.py' and native.is_file() and path.read_bytes().replace(b'\r\n',b'\n')==
            native.read_bytes().replace(b'\r\n',b'\n'),'loaded_reader_dependency_changed:'+relative)
        checked.append({'workspace_path':relative,'canonical_lf_sha256':hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()})
    adapter=Path(seal.__file__).read_bytes().replace(b'\r\n',b'\n')
    need(adapter==(source/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py').read_bytes().replace(b'\r\n',b'\n'),
         'archive_adapter_differs_from_declared_source')
    need(checked,'loaded_reader_dependency_inventory_empty');return checked

def analyze(data,pointer_path,seal,output):
    from Scripts.StructTrain.AxoneTimeLearner import arbor_transfer_runtime as t
    h=t.h
    need(socket.gethostname().upper()=='AQUA3060','server15_required')
    data,_,_=seal.root_identity(data,h.ARCHIVE);output=output.resolve()
    need(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_analysis_directory_required');output.mkdir()
    result={'kind':'axone_trained_arbor_transfer_analysis','schema_version':1,'analysis_complete':False,'model_executed':False,
        'classification_evaluated':False,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        pointer=h.verified_pointer(data,pointer_path,seal,True);gate=h.member(data,pointer['attempt_relative'])
        recipe=h.read(gate/'source-protocol.json');verdict=h.read(gate/'result.json');selected=verdict['selected_test_id']
        need(recipe['kind']=='axone_trained_arbor_transfer_contract' and recipe['protocol_id']==t.PROTOCOL and
            verdict['expected_cases']==1 and isinstance(selected,str) and selected.startswith(t.TEST_PREFIX) and
            selected in recipe['expected_test_ids'],'native_selected_case_scope')
        case=selected[len(t.TEST_PREFIX):];need(case in t.design.ids(),'native_case_identity')
        tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==selected and
            tests[0].get('status')=='run' and tests[0].get('result')=='completed' and
            not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')),'native_XML_inventory')
        source,declared=h.checked_source({'gate':gate,'protocol':recipe})
        producer_modules(source,seal)
        own=t.SCRIPTS+'arbor_transfer_audit.py'
        need(own in declared and Path(__file__).read_bytes().replace(b'\r\n',b'\n')==
            h.member(source,own).read_bytes().replace(b'\r\n',b'\n'),'reader_differs_from_declared_source')
        index=h.read(source/(t.RUNTIME+'conditions.json'));condition=h.source_document(source,declared,index['configurations'][case])
        t.runtime_configuration(source,condition,declared)
        root_commit=h.read(gate/'runtime.json')['source_closure']['root']['head']
        actual=t.recheck(source,source,root_commit,data,condition,seal);binding=condition['training_binding']
        folder=gate/'native-gate/native/AxoneTrainedArborTransfer'/case;study=h.read(folder/'study.json')
        records={r['path']:r for r in study['artifacts']}
        need(len(records)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*records},'output_artifact_inventory')
        expected={'condition.json','parent-training.json','parent-network.json','arbor-archive.json','single-events.json',
            'joint-events.json','cold-private-events.json','cold-private-sandbox.json','single.csv','joint.csv','cold-private.csv'}
        need(set(records)=={name+'.zlib' for name in expected},'closed_output_artifact_roster')
        codec=h.load('trained_arbor_independent_codec',source/(t.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        payloads={name:codec.payload(folder,records[name+'.zlib']) for name in expected}
        def doc(name):return json.loads(payloads[name])
        need(canonical(doc('condition.json'))==canonical(condition) and payloads['parent-network.json']==actual['item']['archive_raw'] and
            payloads['parent-training.json']==actual['item']['report_raw'],'executed_input_or_parent_changed')
        need(study['kind']=='axone_trained_arbor_transfer_observation' and study['id']==case and study['span_ms']==condition['span_ms'] and
            study['complete'] is True and study['windows']==3 and study['samples_per_window']==30001 and
            study['training_complete'] is binding['training_complete'] and study['training_state']==binding['training_state'] and
            study['native_manifest_sha256']==binding['native_pointer']['manifest_sha256'] and
            study['analysis_manifest_sha256']==binding['analysis_pointer']['manifest_sha256'] and
            all(study[k] is False for k in ('new_training','classification_evaluated','training_attestation_transferred')),'study_scope')
        learned,converted=doc('parent-network.json'),doc('arbor-archive.json')
        archive_result=archives(learned,converted,payloads['parent-training.json'],condition)
        raw_frames=[payloads[name+'.csv'] for name in ('single','joint','cold-private')]
        checked=traces(raw_frames,condition['expected_source_ticks'])
        documents=[doc(name+'-events.json') for name in ('single','joint','cold-private')]
        observations(documents,checked,learned['physical_identity']);sandbox(doc('cold-private-sandbox.json'))
        need(study['single_joint_bytewise_equal'] is True and study['single_cold_private_bytewise_equal'] is True,'producer_parity_flags')
        mutations=[]
        def reject(label,operation):
            try:operation()
            except (ValueError,RuntimeError,AssertionError):mutations.append({'id':label,'rejected':True})
            else:raise ValueError('arbor_transfer_mutation_accepted:'+label)
        rows=raw_frames[0].splitlines(keepends=True)
        reject('same_missing_last_sample_in_all_three',lambda:traces([b''.join(rows[:-1])]*3,condition['expected_source_ticks']))
        changed=list(rows);fields=changed[1].decode().strip().split(',');fields[1]='0.001';changed[1]=(','.join(fields)+'\n').encode()
        reject('same_wrong_clock_in_all_three',lambda:traces([b''.join(changed)]*3,condition['expected_source_ticks']))
        changed=list(rows);tick=condition['expected_source_ticks'][0];fields=changed[tick+1].decode().strip().split(',');fields[2]='0'
        changed[tick+1]=(','.join(fields)+'\n').encode()
        reject('same_wrong_source_in_all_three',lambda:traces([b''.join(changed)]*3,condition['expected_source_ticks']))
        changed=list(rows);fields=changed[1].decode().strip().split(',');fields[3]=repr(math.nextafter(float(fields[3]),math.inf))
        changed[1]=(','.join(fields)+'\n').encode()
        reject('one_ULP_joint_waveform_change',lambda:traces([raw_frames[0],b''.join(changed),raw_frames[2]],condition['expected_source_ticks']))
        changed=deepcopy(documents);changed[0]['source_events'][0]['onset_tick']+=1
        reject('event_metadata_disagrees_with_samples',lambda:observations(changed,checked,learned['physical_identity']))
        changed=deepcopy(converted);changed['lineage']['training_report_sha256']='0'*64
        changed['sha256']=canonical({k:v for k,v in changed.items() if k!='sha256'})
        reject('self_consistent_archive_with_wrong_training_lineage',lambda:archives(learned,changed,payloads['parent-training.json'],condition))
        h.verified_pointer(data,pointer_path,seal,True)
        dependencies=producer_modules(source,seal)
        result.update(analysis_complete=True,native_execution_verified=True,condition_id=case,span_ms=condition['span_ms'],
            training_complete=binding['training_complete'],training_state=binding['training_state'],native_manifest_sha256=pointer['manifest']['sha256'],
            native_pointer_sha256=hashlib.sha256(Path(pointer_path).read_bytes()).hexdigest(),windows=3,samples=90003,signal_values=990033,
            archive=archive_result,frames=checked,mutation_checks=mutations,all_three_raw_recordings_bytewise_equal=True,
            parent_native_manifest_sha256=binding['native_pointer']['manifest_sha256'],
            parent_analysis_manifest_sha256=binding['analysis_pointer']['manifest_sha256'],source_closure=h.read(gate/'runtime.json')['source_closure'],
            reader_dependencies=dependencies)
    except Exception:result['error']=traceback.format_exc()
    (output/'result.json').write_bytes(t.design.encoded(result));return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','native-pointer','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--archive-adapter-sha256',required=True);a=p.parse_args()
    need(hashlib.sha256(a.archive_adapter.read_bytes()).hexdigest()==a.archive_adapter_sha256,'archive_adapter_changed')
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_lineage as h
    seal=h.load('trained_arbor_audit_archive',a.archive_adapter)
    result=analyze(a.data_root,a.native_pointer,seal,a.output)
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','condition_id','samples','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
