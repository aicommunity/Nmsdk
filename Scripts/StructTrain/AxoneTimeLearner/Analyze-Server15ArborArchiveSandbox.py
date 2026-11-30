"""Audit retained archive/sandbox traces; never accept an entire failed P8 gate."""
from __future__ import annotations

import argparse
from copy import deepcopy
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
import re
from pathlib import Path,PurePosixPath
import socket
import struct
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET

READER='Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15ArborArchiveSandbox.py'
REPO=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
ROUNDTRIPS={'RoundtripsOneReceiver':1,'RoundtripsTwoReceivers':2,'RoundtripsFourReceivers':4,
    'RoundtripsEightReceivers':8,'RoundtripsSixteenReceivers':16,
    'PreservesIndividualDelayAndReceiverResistance':2,'PreservesPrimaryTreeOutputInsteadOfRewiringItToAnAlias':2}
REPLAYS={f'Replays{name}ReceiversWithoutMovingTheWorkingClock':n for name,n in (('Two',2),('Four',4),('Eight',8),('Sixteen',16))}
REPLAYS['ReplaysOneReceiverWithoutMovingTheWorkingClock']=1
KIND='axone_arbor_archive_sandbox_analysis'


def need(value,reason):
    if not value:raise RuntimeError('arbor_archive_sandbox_'+reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):return json.loads(Path(path).read_bytes())


def member(root,name):
    need(isinstance(name,str) and name and '\\' not in name and ':' not in name and
        not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts,'invalid_member')
    path=(root/name).resolve(strict=True);need(path.is_relative_to(root),'member_escape');return path


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def edges(values):
    result=[]
    for i,value in enumerate(values):
        if value>.5 and (i==0 or values[i-1]<=.5):result.append([i,i+1])
        elif value>.5:result[-1][1]=i+1
    return result


def trace(raw,count):
    columns=['tick','time','source','first','last']
    for i in range(1,count+1):columns.extend(f'r{i}_{suffix}' for suffix in ('soma1','soma2','decision','output'))
    data={name:[] for name in columns};reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''))
    need(reader.fieldnames==columns,'raw_columns')
    for tick,row in enumerate(reader):
        need(None not in row and all(v is not None for v in row.values()) and row['tick']==str(tick),'raw_row_inventory')
        values={name:float(row[name]) for name in columns}
        need(all(math.isfinite(v) for v in values.values()) and abs(values['time']-tick/2000)<=1e-12,'raw_clock_or_nonfinite')
        for name,value in values.items():data[name].append(value)
    need(len(data['tick'])==601 and set(data['source'])=={0.,1.} and edges(data['source'])==[[20,22],[180,182]],'raw_actual_source')
    return data,{'samples':601,'columns':len(columns),'scalar_values':601*len(columns),
        'csv_sha256':sha(raw),'source_events':edges(data['source']),
        'terminal_events':{name:edges(data[name]) for name in ('first','last')},
        'receiver_output_events':{f'r{i}':edges(data[f'r{i}_output']) for i in range(1,count+1)}}


def equal_traces(raws,count):
    checked=[trace(raw,count) for raw in raws]
    need(all(raw==raws[0] for raw in raws),'raw_replay_difference')
    return checked


def number(nodes,path,name,expected):
    value=nodes[path]['parameters'][name]
    need(value['binding'] is False and value['data']=={'type':'binary64','value':struct.pack('>d',expected).hex()},
        'declared_parameter:'+path+':'+name)


def synapse(nodes,receiver,membrane):
    found=[path for path in nodes if path.startswith('$.'+receiver+'.') and path.endswith('.'+membrane+'.ExcSynapse1')]
    need(len(found)==1,'unique_receiver_bank');return found[0]


def package(value,count,canonical,audit_snapshot,images,classes,heterogeneous=False,primary=False,legacy=False):
    need(value['kind']==('axone_network_archive' if legacy else 'axone_arbor_network_archive') and
        value['schema_version']==1 and value['dynamic_checkpoint'] is False and value['training_attested'] is False and
        value['lineage_role']=='external_reference_only' and value['sha256']==canonical({k:v for k,v in value.items() if k!='sha256'}),
        'archive_scope_or_digest')
    if not legacy:need(value['classifier_attested'] is False,'archive_classifier_attestation')
    nodes=audit_snapshot(value['graph']);definitions=images(value['class_definitions'])
    need(value['image_definitions_sha256']==canonical(definitions) and classes(nodes)<=set(definitions),'archive_image_closure')
    declared=set()
    for image in value['class_definitions']:
        need(set(image['dependencies'])<=declared and image['snapshot']['component_class']==
            (image['name'] if image['kind']=='native_required' else image['base_class']),'archive_image_order')
        declared.add(image['name'])
    bindings=value['bindings'];receivers=bindings.get('receivers')
    if legacy:receivers=[{'id':'r1','receiver':bindings['receiver'],'paths':bindings['paths']}]
    need(bindings['dataset']=='DatasetMatrix' and bindings['tree']=='Axon' and len(receivers)==count and
        [r['id'] for r in receivers]==[f'r{i}' for i in range(1,count+1)],'archive_complete_roster')
    names=[r['receiver'] for r in receivers]
    need(len(set(names))==count and nodes['$']['child_order']==['DatasetMatrix','Axon',*names] and
        all(n['frequency_hz']=='2000' for n in nodes.values()),'archive_closed_root_or_clock')
    generator=nodes['$.DatasetMatrix.Generator1']
    need(generator['class']=='NPulseGeneratorTransit','archive_ordinary_generator')
    for name,value0 in (('Amplitude',1.),('PulseLength',.001),('Frequency',0.),('Delay',0.),('FrequencyDeviation',0.)):
        number(nodes,'$.DatasetMatrix.Generator1',name,value0)
    need(nodes['$.DatasetMatrix']['parameters']['MatrixData']['data']=={'type':'binary64_matrix','rows':'2','columns':'1',
        'value':[[struct.pack('>d',v).hex()] for v in (.01,.08)]},'archive_source_pattern')
    number(nodes,'$.Axon.First.Delay1','DelayTime',.007 if heterogeneous else .002)
    native_bindings=value['graph']['identity']['model']['bindings']
    for i,receiver in enumerate(receivers):
        need(len(receiver['paths'])==2 and [p['port'] for p in receiver['paths']]==['first','last'],'archive_paths')
        for p,path in enumerate(receiver['paths']):
            bank=synapse(nodes,receiver['receiver'],path['membrane'])
            expected='tree_output' if primary and i==count-1 and p==1 else 'section_output'
            if not legacy:need(path['source_endpoint']==expected,'archive_endpoint_role')
            source='$.Axon:Output' if expected=='tree_output' else '$.Axon.'+('First' if p==0 else 'Last')+':Output'
            links=[b for b in native_bindings if b['target']==bank+':Input']
            need(links==[{'target':bank+':Input','source':source,'slot':'0','kind':'property_pointer'}],
                'archive_endpoint_not_actual')
            number(nodes,bank,'Resistance',43e6 if heterogeneous and i==count-1 and p==0 else 86e6)
    return {'receivers':count,'nodes':len(nodes),'archive_sha256':value['sha256'],
        'model_sha256':value['graph']['identity']['sha256'],'image_definitions_sha256':value['image_definitions_sha256']}


def window(value,samples,maximum,complete):
    need(value['kind']=='axone_arbor_sandbox_window' and value['schema_version']==1 and value['samples']==samples and
        value['maximum_samples']==maximum and value['complete'] is complete and value['working_context_unchanged'] is True and
        value['private_calculation_failed'] is False and value['training_attested'] is False and
        value['classification_attested'] is False and value['dynamic_checkpoint_restored'] is False and
        abs(value['candidate_clock_s']-samples/2000)<=1e-12,'sandbox_window_metadata')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','reader-source-commit'):p.add_argument('--'+name,required=True)
    p.add_argument('--diagnostic-failed-gate',action='store_true');a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060','server15_required')
    need(re.fullmatch('[0-9a-f]{40}',a.reader_source_commit) is not None,'reader_revision_format')
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    code=Path(__file__).read_bytes()
    registered=subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(REPO),'show',a.reader_source_commit+':'+READER])
    need(code==registered and sha(a.archive_adapter.read_bytes())==a.archive_adapter_sha256,'reader_or_adapter_registration')
    seal=load(a.archive_adapter,'arbor_archive_sandbox_seal');data,_,_=seal.root_identity(a.data_root,a.archive_id)
    output=a.output.resolve();need(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_external_output_required');output.mkdir()
    result={'kind':KIND,'schema_version':1,'analysis_complete':False,'models_executed':False,'full_P8_accepted':False,
        'independent_scope':'archive_and_sandbox_only','reader_source_commit':a.reader_source_commit,'producer_sha256':sha(code),
        'diagnostic_failed_gate_requested':a.diagnostic_failed_gate,'classification_evaluated':False,'scientific_training_result':None}
    try:
        pointer_path=a.gate_pointer.resolve(strict=True);need(pointer_path.is_relative_to(data/'Seals'),'gate_pointer_scope')
        seal.verify(argparse.Namespace(data_root=data,archive_id=a.archive_id,verify_pointer=pointer_path,maximum_bytes=64*1024**3,maximum_files=1000000))
        pointer=read(pointer_path);status=pointer['status'];evidence=status['process_evidence']
        need(status['role']=='native' and status['process_closure']=='bound_windows_job_closed' and
            evidence['runtime_provenance']=='loaded_files_captured' and evidence['cooperative_capture']=='completed','closed_captured_native_required')
        overall=status['native_checks_passed'] is True and status['validity']=='valid'
        need(overall or (a.diagnostic_failed_gate and status['native_checks_passed'] is False),'failed_gate_requires_diagnostic_mode')
        gate=member(data,pointer['attempt_relative']);runtime=read(gate/'runtime.json');protocol=read(gate/'source-protocol.json');terminal=read(gate/'result.json')
        need(protocol['kind']=='axone_arbor_attachment_foundations_contract' and protocol['protocol_id'] in
            ('P8-arbor-foundations-v5','P8-arbor-foundations-v6') and terminal['expected_cases']==106 and terminal['selected_test_id'] is None,
            'full_registered_native_inventory_required')
        tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==106 and {t.get('classname')+'.'+t.get('name') for t in tests}==set(protocol['expected_test_ids']) and
            all(t.get('status')=='run' and t.get('result')=='completed' and not list(t.iter('skipped')) for t in tests),'native_xml_inventory')
        selected=[t for t in tests if t.get('classname') in ('AxoneArborArchiveCheck','AxoneArborSandboxCheck')]
        need(len(selected)==25 and all(not list(t.iter('failure')) for t in selected),'selected_native_cases_must_all_pass')
        source=Path(runtime['windows_source_root']).resolve(strict=True)
        need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')),'native_frozen_sdk_scope');sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_snapshot,_classes
        from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
        need(source_closure(source)==runtime['source_closure'],'native_sdk_changed')
        for record in protocol['source_records']:
            raw=member(source,record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            need(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'native_registered_source_changed')
        folder=gate/'native-gate/native/AxoneNativeProbe';rows=[];raw_windows=0;scalar_values=0
        sample_archive=sample_raw=sample_primary=sample_window=None
        for name,count in ROUNDTRIPS.items():
            case=folder/name;heterogeneous=name=='PreservesIndividualDelayAndReceiverResistance';primary=name=='PreservesPrimaryTreeOutputInsteadOfRewiringItToAnAlias'
            archive=read(case/'archive.json');checked=package(archive,count,canonical,audit_snapshot,_images,_classes,heterogeneous,primary)
            check=read(case/'roundtrip.json')
            need(check=={'kind':'axone_arbor_archive_roundtrip','receivers':count,'samples_per_window':601,'bytewise_equal':True,
                'heterogeneous_overlay':heterogeneous,'primary_tree_output_used':primary,'new_training':False,'dynamic_checkpoint':False},'roundtrip_report')
            raws=[(case/(n+'.csv')).read_bytes() for n in ('before_import','after_import')];traces=equal_traces(raws,count)
            if heterogeneous:
                need(traces[0][0]['r1_soma1']!=traces[0][0]['r2_soma1'],'heterogeneous_receiver_effect_missing')
                need([a0-b0 for (a0,_),(b0,_) in zip(traces[0][1]['terminal_events']['first'],traces[0][1]['terminal_events']['last'])]==[10,10],
                    'heterogeneous_delay_effect_missing')
            rows.append({'test':name,'scope':'archive_roundtrip','archive':checked,'traces':[t[1] for t in traces],'all_raw_bytes_equal':True})
            raw_windows+=2;scalar_values+=sum(t[1]['scalar_values'] for t in traces)
            if sample_archive is None:sample_archive,sample_raw=archive,raws[0]
            if primary:sample_primary=archive
        for name,count in REPLAYS.items():
            case=folder/name;raws=[(case/(n+'.csv')).read_bytes() for n in ('working_reference','sandbox-trace','working_without_another_reset')]
            traces=equal_traces(raws,count);check=read(case/'sandbox-replay.json')
            need(check=={'kind':'axone_arbor_sandbox_replay','receivers':count,'samples_per_window':601,'private_trace_equal':True,
                'live_without_reset_trace_equal':True,'private_clock_distinct':True,'working_root_retained':True,'training_performed':False},'sandbox_replay_report')
            value=read(case/'sandbox-window.json');window(value,601,601,True);sample_window=value
            rows.append({'test':name,'scope':'sandbox_replay','receivers':count,'traces':[t[1] for t in traces],
                'private_and_working_without_reset_raw_bytes_equal':True,'clock_and_object_ownership':'native_assertions_only'})
            raw_windows+=3;scalar_values+=sum(t[1]['scalar_values'] for t in traces)
        case=folder/'CandidateDelayChangesDoNotModifyTheWorkingAxon';candidate_raw=(case/'sandbox-trace.csv').read_bytes();candidate=trace(candidate_raw,2)
        window(read(case/'sandbox-window.json'),601,601,True)
        need([a0-b0 for (a0,_),(b0,_) in zip(candidate[1]['terminal_events']['first'],candidate[1]['terminal_events']['last'])]==[10,10],
            'candidate_delay_not_observed')
        rows.append({'test':case.name,'scope':'private_candidate_trace_only','trace':candidate[1],
            'working_parameter_preservation':'native_assertion_only; no before/after physical snapshots retained in this case'})
        raw_windows+=1;scalar_values+=candidate[1]['scalar_values']
        extra=folder/'ExportLeavesEveryLiveRootAndTheClockUnchanged';package(read(extra/'archive.json'),2,canonical,audit_snapshot,_images,_classes)
        extra=folder/'SingleReceiverPhysicalSnapshotAgreesWithTheExistingArchive';legacy=read(extra/'legacy.json');arbor=read(extra/'arbor.json')
        package(legacy,1,canonical,audit_snapshot,_images,_classes,legacy=True);package(arbor,1,canonical,audit_snapshot,_images,_classes)
        need(legacy['graph']['identity']==arbor['graph']['identity'] and legacy['image_definitions_sha256']==arbor['image_definitions_sha256'],
            'single_receiver_compatibility')
        window(read(folder/'EnforcesSampleBudgetAndCalculateAdvanceOrder'/'budget.json'),3,3,True)
        window(read(folder/'PartialWindowsRemainIncomplete'/'partial.json'),1,10,False)
        mutations=[]
        def rejected(name,action):
            try:action()
            except (RuntimeError,ValueError):mutations.append({'id':name,'rejected':True})
            else:raise RuntimeError('arbor_archive_sandbox_mutation_accepted:'+name)
        lines=sample_raw.decode().splitlines();header=lines[0].split(',')
        def csv_mutation(column,value):
            changed=lines[:];fields=changed[1].split(',');fields[header.index(column)]=value;changed[1]=','.join(fields)
            return ('\n'.join(changed)+'\n').encode()
        rejected('false_source_sample',lambda:trace(csv_mutation('source','.125'),1))
        rejected('missing_last_sample',lambda:trace(('\n'.join(lines[:-1])+'\n').encode(),1))
        rejected('nonuniform_clock',lambda:trace(csv_mutation('time','.1'),1))
        rejected('false_equal_replay',lambda:equal_traces([sample_raw,csv_mutation('r1_soma1','.125')],1))
        changed=deepcopy(sample_archive);changed['sha256']='0'*64
        rejected('archive_checksum',lambda:package(changed,1,canonical,audit_snapshot,_images,_classes))
        changed=deepcopy(sample_primary);changed['bindings']['receivers'][-1]['paths'][1]['source_endpoint']='section_output'
        changed['sha256']=canonical({k:v for k,v in changed.items() if k!='sha256'})
        rejected('primary_output_role_relabelled',lambda:package(changed,2,canonical,audit_snapshot,_images,_classes,primary=True))
        changed=deepcopy(sample_window);changed['samples']=600
        rejected('false_complete_window',lambda:window(changed,601,601,True))
        need(source_closure(source)==runtime['source_closure'],'native_sdk_changed_during_analysis')
        seal.verify(argparse.Namespace(data_root=data,archive_id=a.archive_id,verify_pointer=pointer_path,maximum_bytes=64*1024**3,maximum_files=1000000))
        result.update(analysis_complete=True,overall_native_gate_passed=overall,native_cases=106,
            selected_native_cases=25,selected_trace_cases=len(rows),raw_windows=raw_windows,raw_samples=601*raw_windows,
            scalar_values_checked=scalar_values,input_scope={'M':2,'source_isi_s':[.01,.08],'frequency_hz':2000,'samples_per_window':601},
            rows=rows,mutation_checks=mutations,source_commit=runtime['source_closure']['root']['head'],
            native_manifest_sha256=pointer['manifest']['sha256'],native_pointer_sha256=sha(pointer_path.read_bytes()),
            unselected_groups_not_independently_audited=True,lifecycle_rejection_assertions_independently_recomputed=False,
            sandbox_claim_scope='all retained observable signals; no universal proof of hidden-state or lifetime isolation')
    except Exception:result['error']=traceback.format_exc()
    (output/'analysis-producer.py').write_bytes(code)
    (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','overall_native_gate_passed','raw_windows','raw_samples','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
