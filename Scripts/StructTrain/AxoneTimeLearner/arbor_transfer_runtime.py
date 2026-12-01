"""Bind the fifty P8 transfer cases to real P5 outcomes and component admissions."""
from __future__ import annotations
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parent))
import trained_arbor_transfer as design
import all_span_local_evaluation as e
from main_capacity import DiskCapacity,record
from main_execution_budget import GIB,validate_limits

h=e.h;BASE=design.BASE;SCRIPTS=design.SCRIPTS
RUNTIME=BASE+'P8/trained-arbor-transfer-v1/'
PROTOCOL='P8-trained-arbor-transfer-v1'
KIND='axone_trained_arbor_transfer_condition'
TEST_PREFIX='P8TrainedM4/AxoneTrainedArborTransfer.PreservesTheRealM4ArchiveInSingleJointAndColdPrivateReadouts/'
CLAIMS=Path(r'C:\Projects\nmsdk-axone-control\trained-arbor-transfer-claims-v1')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
ADMISSIONS={
    'decoder':('P8-trained-arbor-transfer-admission-v1','axone_trained_arbor_transfer_admission_contract',
               ['AxoneArborTransferPlan.'+n for n in design.PLAN_TESTS]),
    'binding':('P8-single-receiver-arbor-binding-v1','axone_arbor_binding_contract',
               ['AxoneArborBindingCheck.'+n for n in design.BINDING_TESTS])}
OWN=[SCRIPTS+n for n in ('arbor_transfer_runtime.py','arbor_transfer_audit.py','test_arbor_transfer_audit.py',
    'Prepare-Server15ArborTransferRuntimeSource.py','Run-Server15NativeGate.py','main_execution_budget.py',
    'main_capacity.py','all_span_local_evaluation.py','main_evaluation_lineage.py','p5_reader_registration.py',
    'Analyze-Server15CanonicalStudy.py','Seal-Server15Attempt.py')]
OWN += [SCRIPTS+n for n in ('run_arbor_transfer_case.py','test_arbor_transfer_dispatch.py',
    'main_evaluation_claim.py','windows_owned_worker.py','windows_worker_probe.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/TrainedArborRuntimeProtocol.ru.md']
OWN += ['Docs/StructTrain/AxoneTimeLearner/TrainedArborDispatchProtocol.ru.md']
OWN += [SCRIPTS+n for n in ('run_arbor_transfer_batch.py','test_arbor_transfer_batch.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/TrainedArborMatrixProtocol.ru.md']

def limits():
    return {'maximum_wall_seconds':3600,'maximum_memory_bytes':4*GIB,'maximum_primary_bytes':2*GIB,
        'maximum_log_bytes':64*1024**2,'minimum_free_bytes':64*GIB,'guard_poll_seconds':1.,
        'maximum_windows':3,'maximum_samples':90003,'forecast_is_measurement_of_current_condition':False,
        'primary_limit_semantics':'sampled_stop_threshold_not_atomic_byte_ceiling'}

def dispatch_limits():
    return {'metadata_retention_reservation_bytes':128*1024**2,'metadata_stop_margin_bytes':1024**2,
        'analysis_job_memory_bytes':4*GIB,'analysis_job_maximum_processes':16,'analysis_job_wall_seconds':3600,
        'metadata_reservation_automatically_released':False,'native_replay_after_analysis_failure_allowed':False}

def source_projection(c):
    result=deepcopy(c)
    for key in ('source_prototype_record','training_condition_record','training_condition_sha256','component_admissions',
                'binding_source_commit','execution_limits','dispatch_limits','capacity_policy','dispatch_claim_directory','external_data_inputs'):
        result.pop(key,None)
    result.update(kind='axone_trained_arbor_transfer_source',runtime_execution_allowed=False,training_binding=None)
    return result

def runtime_configuration(source,c,declared=None):
    h.need(c.get('kind')==KIND and c.get('runtime_execution_allowed') is True and c.get('id') in design.ids(),
           'arbor_transfer_bound_condition_required')
    h.need({'source_prototype_record','training_condition_record','training_condition_sha256','training_binding',
        'component_admissions','execution_limits','dispatch_limits','capacity_policy','dispatch_claim_directory','external_data_inputs'}<=set(c),
        'arbor_transfer_real_runtime_bindings_required')
    def document(r):
        if declared is not None:return h.source_document(source,declared,r)
        h.need(design.source_record(source,r['workspace_path'])==r,'arbor_transfer_source_document_changed')
        return h.read(source/r['workspace_path'])
    prototype=document(c['source_prototype_record']);training=document(c['training_source_record']);corpus=document(c['corpus_record'])
    design.validate(prototype,training,corpus)
    h.need(source_projection(c)==prototype,'arbor_transfer_runtime_changed_source_design')
    actual_training=document(c['training_condition_record'])
    raw=h.member(source,c['training_condition_record']['workspace_path']).read_bytes()
    h.need(h.sha(raw)==c['training_condition_sha256'] and actual_training['id']==c['id'],'arbor_transfer_published_training_changed')
    binding=c['training_binding']
    h.need(binding['id']==c['id'] and type(binding['training_complete']) is bool and type(binding['training_presentations']) is int and
        isinstance(binding['training_state'],str) and binding['training_state'] and set(c['component_admissions'])==set(ADMISSIONS),
        'arbor_transfer_parent_or_admission_scope')
    validate_limits(c['execution_limits']);h.need(c['execution_limits']==limits(),'arbor_transfer_resource_scope')
    h.need(c['dispatch_limits']==dispatch_limits(),'arbor_transfer_dispatch_resource_scope')
    h.need(c['dispatch_claim_directory']==str(CLAIMS),'arbor_transfer_claim_registry_changed')
    h.need({r['name'] for r in c['external_data_inputs']}=={'archive_marker','decoder_admission','binding_admission',
        'training_native_pointer','training_analysis_pointer','training_archive','training_report'} and
        len(c['external_data_inputs'])==7,'arbor_transfer_external_input_scope')
    return {'prototype':prototype,'training':training,'corpus':corpus,'actual_training':actual_training}

def admissions(source,objects,commit,data,paths,seal):
    h.need(set(paths)==set(ADMISSIONS),'arbor_transfer_two_component_admissions_required')
    def git(repo,*args):
        env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
        return subprocess.check_output([GIT,'-C',str(repo),*args],env=env).decode().strip()
    result={};trees={}
    for role,(protocol_id,kind,tests) in ADMISSIONS.items():
        path=Path(paths[role]);pointer=h.verified_pointer(data,path,seal,True);folder=h.member(data,pointer['attempt_relative'])
        recipe=h.read(folder/'source-protocol.json');verdict=h.read(folder/'result.json')
        h.need(recipe['protocol_id']==protocol_id and recipe['kind']==kind and set(recipe['expected_test_ids'])==set(tests) and
            verdict['expected_cases']==len(tests) and verdict['selected_test_id'] is None,'arbor_transfer_full_component_admission_required')
        actual=list(ET.parse(folder/'native-gate/native.xml').iter('testcase'))
        h.need(len(actual)==len(tests) and {t.get('classname')+'.'+t.get('name') for t in actual}==set(tests) and
            all(t.get('status')=='run' and t.get('result')=='completed' and not list(t.iter('failure')) and not list(t.iter('skipped')) for t in actual),
            'arbor_transfer_admission_XML_inventory')
        h.checked_source({'gate':folder,'protocol':recipe})
        compared=set()
        for r in recipe['source_records']:
            name=r['workspace_path']
            if name.endswith(('.cpp','.h','.inc')) or name.endswith('CMakeLists.txt'):
                h.need(design.source_record(source,name)==r,'arbor_transfer_admitted_Cpp_changed:'+name);compared.add(name)
        h.need({'Tests/Integration/Support/AxoneArborTransferPlan.h','Tests/Integration/Support/AxoneTrainedArborTransfer.inc'}.issubset(compared),
               'arbor_transfer_admitted_decoder_missing')
        runtime=h.read(folder/'runtime.json')
        current_trees={}
        for module in ('Libraries/Nmsdk-PulseLib','Rdk'):
            previous=runtime['source_closure'][module]['head'];current=git(objects,'ls-tree',commit,module).split()[2]
            old_tree=git(objects/module,'rev-parse',previous+'^{tree}');new_tree=git(objects/module,'rev-parse',current+'^{tree}')
            h.need(old_tree==new_tree,'arbor_transfer_admitted_library_tree_changed:'+module);current_trees[module]=new_tree
        h.need(not trees or current_trees==trees,'arbor_transfer_admissions_disagree_on_libraries');trees=current_trees
        result[role]=e.pointer_record(data,path,pointer)
    return result,trees

def binding_for(data,parent,item):
    return dict(item['entry'],native_pointer=e.pointer_record(data,parent['native']['pointer_path'],parent['native']['pointer']),
        analysis_pointer=e.pointer_record(data,parent['analysis_path'],parent['analysis_pointer']),
        cold_analysis_pointer=e.pointer_record(data,parent['cold_path'],parent['cold_pointer']))

def external_inputs(data,c):
    binding=c['training_binding']
    paths=[('archive_marker',data/'archive.root.json'),
        ('training_native_pointer',h.member(data,binding['native_pointer']['archive_relative'])),
        ('training_analysis_pointer',h.member(data,binding['analysis_pointer']['archive_relative'])),
        ('training_archive',h.member(data,binding['archive']['data_relative_path'])),
        ('training_report',h.member(data,binding['training_report']['data_relative_path']))]
    paths += [(role+'_admission',h.member(data,r['archive_relative'])) for role,r in c['component_admissions'].items()]
    return [{'name':name,'path':str(path),'bytes':path.stat().st_size,'sha256':record(path)['sha256']} for name,path in paths]

def check_external_inputs(data,c):
    expected=external_inputs(data,c)
    h.need(len(c['external_data_inputs'])==len(expected)==7 and
        {r['name']:r for r in c['external_data_inputs']}=={r['name']:r for r in expected},'arbor_transfer_external_inputs_not_actual_dependencies')

def recheck(source,objects,commit,data,c,seal):
    checked=runtime_configuration(source,c)
    admitted,trees=admissions(source,objects,commit,data,
        {k:h.member(data,r['archive_relative']) for k,r in c['component_admissions'].items()},seal)
    h.need(admitted==c['component_admissions'],'arbor_transfer_component_pointer_changed')
    binding=c['training_binding']
    parent=e.parent(data,h.member(data,binding['native_pointer']['archive_relative']),
        h.member(data,binding['analysis_pointer']['archive_relative']),h.member(data,binding['cold_analysis_pointer']['archive_relative']),seal)
    codec=h.load('arbor_transfer_parent_codec',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    item=e.training_entry(data,parent,c['id'],codec)
    h.need(parent['span']==c['span_ms'] and binding_for(data,parent,item)==binding and
        h.sha(item['condition_raw'])==c['training_condition_sha256'],'arbor_transfer_actual_parent_changed')
    check_external_inputs(data,c)
    return {'parent':parent,'item':item,'component_admissions':admitted,'production_library_trees':trees,**checked}

def bind(source,objects,commit,data,admission_paths,pairs,cold_path,capacity_directory,output):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',commit),'arbor_transfer_binding_server_and_commit')
    h.need(not output.exists() and len(pairs)==5,'arbor_transfer_fresh_binding_and_all_five_parents_required')
    seal=h.load('arbor_transfer_binding_seal',source/(SCRIPTS+'Seal-Server15Attempt.py'));data,marker,_=seal.root_identity(data,h.ARCHIVE)
    admitted,trees=admissions(source,objects,commit,data,admission_paths,seal)
    parents={}
    for native,analysis in pairs:
        p=e.parent(data,native,analysis,cold_path,seal);h.need(p['span'] not in parents,'arbor_transfer_duplicate_span_parent');parents[p['span']]=p
    h.need(set(parents)==set(design.SPANS),'arbor_transfer_all_five_actual_spans_required')
    manifest=h.read(source/(design.SOURCE+'manifest.json'));prototypes=manifest['configurations']
    h.need(set(prototypes)==set(design.ids()) and manifest['runtime_execution_allowed'] is False,'arbor_transfer_fifty_prototypes_required')
    capacity_directory=Path(capacity_directory).resolve()
    h.need(capacity_directory.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')),'arbor_transfer_capacity_registry_scope')
    pool=DiskCapacity(capacity_directory) if capacity_directory.exists() else DiskCapacity.create(capacity_directory,data,h.ARCHIVE,marker['volume_serial'],32*GIB)
    h.need(pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
        Path(pool.capability['disk_root']).resolve(strict=True)==data and pool.capability['capacity_bytes']==32*GIB,'arbor_transfer_capacity_volume')
    output.mkdir(parents=True);files={};configurations={}
    codec=h.load('arbor_transfer_binding_codec',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    def write(name,value):
        raw=design.encoded(value);h.need(len(raw)<=1024**2 and name not in files,'arbor_transfer_binding_file_bounds')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files[name]=raw
    for case in sorted(prototypes):
        r=prototypes[case];h.need(design.source_record(source,r['workspace_path'])==r,'arbor_transfer_prototype_changed')
        prototype=h.read(source/r['workspace_path']);p=parents[prototype['span_ms']];item=e.training_entry(data,p,case,codec)
        original=h.read(source/prototype['training_source_record']['workspace_path']);training=deepcopy(item['condition'])
        for key in ('runtime_contract_id','source_configuration_record','cold_initialization_reference','expected_teacher_front_ticks'):training.pop(key)
        training.update(kind=original['kind'],runtime_execution_allowed=False)
        h.need(training==original,'arbor_transfer_parent_input_design_changed')
        runtime_name=BASE+'P5/all-spans-local-m4-runtime-v1/'+case+'.json'
        h.need(h.member(source,runtime_name).read_bytes()==item['condition_raw'],'arbor_transfer_training_runtime_not_published')
        c=deepcopy(prototype);c.update(kind=KIND,runtime_execution_allowed=True,source_prototype_record=r,binding_source_commit=commit,
            training_condition_record=design.source_record(source,runtime_name),training_condition_sha256=h.sha(item['condition_raw']),
            training_binding=binding_for(data,p,item),component_admissions=admitted,execution_limits=limits(),dispatch_limits=dispatch_limits(),
            capacity_policy={'registry_directory':str(pool.directory),'capability_record':record(pool.directory/'capability.json')},
            dispatch_claim_directory=str(CLAIMS))
        c['external_data_inputs']=external_inputs(data,c)
        h.need(len({r['path'] for r in c['external_data_inputs']})==7 and sum(r['bytes'] for r in c['external_data_inputs'])<128*1024**2-4096,
               'arbor_transfer_external_input_envelope')
        name=RUNTIME+case+'.json';write(name,c);configurations[case]=design.source_record(output,name)
        h.need(source_projection(c)==prototype,'arbor_transfer_binding_projection_changed')
    write(RUNTIME+'conditions.json',{'kind':'axone_trained_arbor_transfer_index','schema_version':1,'runtime_execution_allowed':True,
        'protocol_id':PROTOCOL,'configurations':configurations,'bound_condition_ids':sorted(configurations),'models_executed':False})
    names=set(design.source_names(source))|set(e.source_names(source))|set(OWN)|{design.SOURCE+'manifest.json'}|set(files)
    names|={r['workspace_path'] for r in prototypes.values()}
    names|={BASE+'P5/all-spans-local-m4-runtime-v1/'+case+'.json' for case in prototypes}
    records=[design.source_record(output if name in files else source,name) for name in sorted(names)]
    declared={r['workspace_path']:r for r in records}
    for case,r in configurations.items():runtime_configuration(source,h.read(output/r['workspace_path']),declared)
    write(BASE+'protocols/'+PROTOCOL+'.json',{'kind':'axone_trained_arbor_transfer_contract','schema_version':1,'protocol_id':PROTOCOL,
        'runtime_execution_allowed':True,'test_target':'Test_PulseLib_StorageComponents','source_records':records,
        'expected_test_ids':[TEST_PREFIX+case for case in sorted(prototypes)],'bound_condition_ids':sorted(prototypes),
        'one_guarded_condition_per_process_required':True,'full_matrix_execution_allowed':False,'production_library_trees':trees,
        'component_admissions':admitted,'maximum_windows_per_condition':3,'models_executed_by_binder':False,'scientific_matrix_complete':False})
    return files

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','objects-root','data-root','decoder-admission','binding-admission','cold-analysis','capacity-directory','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--parent',nargs=2,type=Path,action='append',required=True)
    a=p.parse_args();files=bind(a.source_root.resolve(strict=True),a.objects_root.resolve(strict=True),a.root_commit,a.data_root,
        {'decoder':a.decoder_admission,'binding':a.binding_admission},a.parent,a.cold_analysis,a.capacity_directory,a.output)
    print(json.dumps({'files':len(files),'bound_conditions':50,'models_executed':False}));return 0
if __name__=='__main__':raise SystemExit(main())
