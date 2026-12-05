"""Bind a declared batch of real audited Main Train outcomes to P6; no models."""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h
from main_capacity import DiskCapacity,record
from main_execution_budget import evaluation_resource_limits

GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BASE=h.BASE;SCRIPTS=h.SCRIPTS
INDEX=BASE+'P6/main-axone-evaluation-index.json'
CONFIGS=BASE+'P6/main-axone-evaluation-v3/'
PROTOCOL=BASE+'protocols/P6-main-axone-evaluation-v3.json'


def git(repo,*args):
    return subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args]).decode().strip()


def declared_document(source,record):
    raw=h.member(source,record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
    h.need(len(raw)==record['canonical_lf_bytes'] and h.sha(raw)==record['canonical_lf_sha256'],'main_eval_binding_source_changed')
    return json.loads(raw)


def pointer_record(data,actual):
    path=actual['pointer_path']
    return {'archive_relative':path.relative_to(data).as_posix(),**record(path),
            'manifest_sha256':actual['pointer']['manifest']['sha256']}


def full_admission_attempt(relative,compiled_root):
    # One published waiter used this name before the binder's historical prefix
    # check was reconciled. This changes naming only; all 25 tests, XML, captured
    # runtime, exact C++ records and library trees are still checked below.
    return type(relative) is str and (relative.startswith('NativeChecks/main-evaluation-admission-full-') or
        (relative=='NativeChecks/p6-main-admission-3b311fbe-01' and
         compiled_root=='3b311fbefe3e79be936a25271cb6a2340bc5e0f7'))


def declaration_admission(source,objects,commit,data,path,seal,generator):
    pointer=h.verified_pointer(data,path,seal,True);folder=h.member(data,pointer['attempt_relative'])
    protocol=h.read(folder/'source-protocol.json');result=h.read(folder/'result.json')
    runtime=h.read(folder/'runtime.json')
    expected=['P6MainPlan.'+name for name in generator.PLAN_TESTS]
    h.need(full_admission_attempt(pointer['attempt_relative'],runtime['source_closure']['root']['head']) and
        protocol['kind']=='axone_main_evaluation_admission_v5_contract' and
        protocol['protocol_id']=='P6-main-axone-evaluation-admission-v10' and
        protocol['expected_test_ids']==expected and result['expected_cases']==len(expected)==25 and result['selected_test_id'] is None,
        'main_eval_binding_full_twenty_five_case_admission_required')
    tests=list(ET.parse(folder/'native-gate/native.xml').iter('testcase'))
    h.need(len(tests)==len(expected) and {t.get('classname')+'.'+t.get('name') for t in tests}==set(expected) and
        all(t.get('status')=='run' and t.get('result')=='completed' and not list(t.iter('failure')) and
            not list(t.iter('skipped')) for t in tests),'main_eval_binding_admission_xml')
    compared=[]
    for r in protocol['source_records']:
        name=r['workspace_path']
        if name.endswith(('.cpp','.h','.inc')) or name.endswith('CMakeLists.txt'):
            raw=h.member(source,name).read_bytes().replace(b'\r\n',b'\n')
            h.need(len(raw)==r['canonical_lf_bytes'] and h.sha(raw)==r['canonical_lf_sha256'],
                   'main_eval_binding_admitted_cpp_changed:'+name);compared.append(name)
    h.need({'Tests/Integration/Support/AxoneMainEvaluationPlan.h','Tests/Integration/Support/AxoneMainRecoveredEvaluation.h',
        'Tests/Integration/Support/AxoneMainRetainedTrainingParent.h','Tests/Integration/Support/AxoneMainEvaluation.inc',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'}.issubset(compared),
        'main_eval_binding_admission_source_scope')
    trees={}
    for module in ('Libraries/Nmsdk-PulseLib','Rdk'):
        previous=runtime['source_closure'][module]['head'];current=git(objects,'ls-tree',commit,module).split()[2]
        old_tree,new_tree=(git(objects/module,'rev-parse',head+'^{tree}') for head in (previous,current))
        h.need(old_tree==new_tree,'main_eval_binding_library_tree_changed:'+module);trees[module]=new_tree
    return pointer,{'compiled_cpp_records_compared':compared,'production_library_trees':trees,
                    'scope':'declaration_admission_not_model_evaluation'}


def parent_binding(data,native_path,analysis_path,seal):
    parent=h.native_case(data,native_path,seal,'training')
    analysis=h.training_analysis(data,analysis_path,seal,parent);case_id=parent['case_id']
    folder=parent['gate']/'native-gate/native/AxoneMainTraining'/case_id;study=h.read(folder/'study.json')
    h.need(study['complete'] is True and study['id']==case_id,'main_eval_binding_parent_incomplete')
    records={r['path']:r for r in study['artifacts']};h.need(len(records)==len(study['artifacts']),'main_eval_binding_parent_duplicate_artifact')
    codec=h.load('main_eval_binding_parent_codec',analysis['source']/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    def payload(name):
        keys=[k for k in (name,name+'.zlib') if k in records]
        h.need(len(keys)==1,'main_eval_binding_parent_payload_inventory:'+name);r=records[keys[0]]
        raw=codec.payload(folder,r)
        return raw,{'data_relative_path':(folder/r['path']).relative_to(data).as_posix(),
                    **{k:r[k] for k in ('encoding','stored_bytes','stored_sha256','raw_bytes','raw_sha256')}}
    archive_raw,archive_record=payload('learned-archive.json');training_raw,training_record=payload('training.json')
    archive=json.loads(archive_raw);training=json.loads(training_raw);checked=analysis['result']['training']
    h.need(training['run_id']==case_id and type(training['training_complete']) is bool and
        training['training_complete'] is checked['exact'] and training['state']==checked['state'] and
        training['actual_presentations']==checked['presentations'] and archive['sha256']==analysis['result']['archive']['sha256'] and
        archive['lineage']['training_report_sha256']==h.sha(training_raw) and archive['training_attested'] is False and
        archive['dynamic_checkpoint'] is False,'main_eval_binding_parent_outcome_changed')
    analysis_file=analysis['folder']/'result.json'
    binding={'analysis_complete':True,'case_id':case_id,'training_complete':training['training_complete'],
        'training_state':training['state'],'training_presentations':training['actual_presentations'],
        'source_input_fingerprint_sha256':archive['lineage']['source_input_fingerprint_sha256'],
        'native_pointer':pointer_record(data,parent),'analysis_pointer':pointer_record(data,analysis),
        'archive':archive_record,'training_report':training_record,
        'training_analysis':{'data_relative_path':analysis_file.relative_to(data).as_posix(),**record(analysis_file)}}
    return {'binding':binding,'parent':parent,'analysis':analysis,
        'source_isi_s':analysis['result']['source_domain']['source_isi_s'],
        'archive_raw':archive_raw,'training_raw':training_raw,'extra_external_inputs':[]}


def bound_parent(source,data,case_id,binding,seal):
    kind=binding.get('provenance_kind','direct_training_v1')
    if kind=='physical_reconstruction_v1':
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_evaluation import resolve
        return resolve(source,data,seal,case_id,binding)
    if kind=='retained_training_payload_v1':
        from Scripts.StructTrain.AxoneTimeLearner.main_retained_training_parent import resolve
        return resolve(source,data,seal,case_id,binding)
    h.need(kind=='direct_training_v1','main_eval_unknown_parent_provenance')
    actual=parent_binding(data,h.member(data,binding['native_pointer']['archive_relative']),
        h.member(data,binding['analysis_pointer']['archive_relative']),seal)
    h.need(actual['binding']==binding and actual['parent']['case_id']==case_id,'main_eval_bound_parent_changed')
    return actual


def bind(source,objects,commit,data,admission_path,pairs,capacity_directory,output,*,recovery_analysis_pointer=None,
         group_control_pointer=None,retained_payload_parents=False):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',commit),'main_eval_binding_server_and_source')
    count=len(pairs)+(10 if recovery_analysis_pointer is not None else 0)+(2 if retained_payload_parents else 0)
    h.need(not output.exists() and 1<=count<=260,'main_eval_binding_new_namespace_and_batch')
    seal=h.load('main_eval_binding_seal',source/(SCRIPTS+'Seal-Server15Attempt.py'))
    data,marker,_=seal.root_identity(data,h.ARCHIVE)
    generator=h.load('main_eval_binding_generator',source/(SCRIPTS+'generate_main_axone_evaluation_source.py'))
    admitted,admission_evidence=declaration_admission(source,objects,commit,data,admission_path,seal,generator)
    resolved={}
    for native,analysis in pairs:
        item=parent_binding(data,native,analysis,seal);case_id=item['binding']['case_id']
        h.need(case_id not in resolved,'main_eval_binding_duplicate_parent_case');resolved[case_id]=item
    if recovery_analysis_pointer is not None:
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_evaluation import collect
        for case_id,item in collect(source,data,seal,recovery_analysis_pointer).items():
            h.need(case_id not in resolved,'main_eval_binding_duplicate_parent_case');resolved[case_id]=item
    if retained_payload_parents:
        from Scripts.StructTrain.AxoneTimeLearner.main_retained_training_parent import collect
        for case_id,item in collect(source,data,seal).items():
            h.need(case_id not in resolved,'main_eval_binding_duplicate_parent_case');resolved[case_id]=item
    cost=h.load('main_eval_binding_cost',source/(SCRIPTS+'bind_main_axone_training.py'))
    basis=cost.cost_basis(seal,data);limits=evaluation_resource_limits(basis)
    group_admission=None
    if group_control_pointer is not None:
        from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as group_control
        group_admission=group_control.verify_control(data,source,commit,seal,group_control_pointer)
    pool=DiskCapacity(capacity_directory)
    h.need(pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
        Path(pool.capability['disk_root']).resolve(strict=True)==data,'main_eval_binding_capacity_volume')
    old=h.read(source/(BASE+'protocols/P6-main-axone-evaluation-source-v3.json'))
    manifest=h.read(source/(BASE+'P4/main-matrix-inputs-v1/manifest.json'))
    originals={}
    for item in manifest['cases']:
        condition=declared_document(source,item)
        if condition['method']=='axone':originals[condition['id']]=(item,condition)
    h.need(len(originals)==260 and set(resolved).issubset(originals),'main_eval_binding_matrix_scope')
    output.mkdir(parents=True)
    def write(name,value):
        raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();h.need(len(raw)<=1024**2,'main_eval_binding_file_size')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(raw)
        return {'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':h.sha(raw)}
    configurations={};bound=[]
    for case_id,(input_record,condition) in sorted(originals.items()):
        prototype_name=BASE+'P6/main-axone-evaluation-source-v1/'+case_id+'.json'
        prototype_raw=(source/prototype_name).read_bytes().replace(b'\r\n',b'\n');prototype=json.loads(prototype_raw)
        h.need(prototype['kind']=='axone_main_evaluation_source_configuration' and prototype['runtime_execution_allowed'] is False and
            prototype['source_condition_record']==input_record,'main_eval_binding_prototype_changed')
        if case_id not in resolved:
            configurations[case_id]={'workspace_path':prototype_name,'canonical_lf_bytes':len(prototype_raw),'canonical_lf_sha256':h.sha(prototype_raw)}
            continue
        entry=resolved[case_id];binding=entry['binding'];corpus=declared_document(source,prototype['corpus_record'])
        parent_input=h.source_document(entry['analysis']['source'],entry['analysis']['declared'],input_record)
        h.need(parent_input==condition and binding['source_input_fingerprint_sha256']==condition['input_fingerprint_sha256'] and
            entry['source_isi_s']==corpus['target']['isi_s'],
            'main_eval_binding_parent_input_changed')
        value=deepcopy(prototype);value.update(kind='axone_main_evaluation_configuration',runtime_execution_allowed=True,
            status='declared_before_evaluation',binding_source_commit=commit,training_binding=binding,execution_limits=limits,
            resource_forecast_basis=basis,capacity_policy={'registry_directory':str(pool.directory),
                'capability_record':record(pool.directory/'capability.json'),'pool_id':pool.capability['pool_id'],
                'capacity_bytes':pool.capability['capacity_bytes']},dispatch_claim_directory=r'C:\Projects\nmsdk-axone-control\main-evaluation-claims-v1')
        if group_admission is not None:
            from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_group_admission import apply_resource_profile
            value=apply_resource_profile(value,group_admission)
        generator.validate(value,condition,corpus)
        paths=[('archive_marker',data/'archive.root.json'),('declaration_admission',admission_path),
            ('training_native_pointer',entry['parent']['pointer_path']),('training_analysis_pointer',entry['analysis']['pointer_path']),
            ('training_archive',data/binding['archive']['data_relative_path']),('training_report',data/binding['training_report']['data_relative_path']),
            ('training_analysis',data/binding['training_analysis']['data_relative_path'])]+entry['extra_external_inputs']
        value['external_data_inputs']=[{'name':name,'path':str(path),**record(path)} for name,path in paths]
        h.need(len(value['external_data_inputs'])==(10 if binding.get('provenance_kind')=='physical_reconstruction_v1' else 7) and
            len({r['path'] for r in value['external_data_inputs']})==len(value['external_data_inputs']) and
            all(0<r['bytes']<=64*1024**2 for r in value['external_data_inputs']) and
            sum(r['bytes'] for r in value['external_data_inputs'])<=128*1024**2-4096,'main_eval_binding_external_input_envelope')
        configurations[case_id]=write(CONFIGS+case_id+'.json',value);bound.append(case_id)
    write(INDEX,{'kind':'axone_main_evaluation_index','schema_version':1,'runtime_execution_allowed':True,
        'protocol_id':'P6-main-axone-evaluation-v3','configurations':configurations,'bound_condition_ids':bound,
        'unbound_condition_ids':sorted(set(originals)-set(bound)),'all_conditions_bound':len(bound)==260,'models_executed':False})
    names={r['workspace_path'] for r in old['source_records']};names.add(INDEX)
    names.update(configurations[k]['workspace_path'] for k in bound)
    names.update(SCRIPTS+n for n in ('bind_main_axone_evaluation.py','run_main_axone_evaluation_case.py','main_evaluation_claim.py','main_execution_budget.py',
        'main_capacity.py','bind_main_axone_training.py','main_evaluation_lineage.py','Run-Server15NativeGate.py',
        'main_recovered_evaluation.py','main_retained_training_parent.py','main_recovered_training.py','main_physical_recovery.py','Analyze-Server15CanonicalStudy.py',
        'run_main_evaluation_pipeline.py','main_evaluation_group_admission.py','main_evaluation_group_state.py',
        'run_main_evaluation_native_group.py'))
    names.add('Tests/Integration/Support/AxoneMainRecoveredEvaluation.h')
    names.add('Tests/Integration/Support/AxoneMainRetainedTrainingParent.h')
    names.update('Tests/Integration/Support/'+n for n in ('AxoneMainPlanPrimitives.h','AxoneMainEvaluationEvidence.h'))
    records=[]
    for name in sorted(names):
        path=output/name if (output/name).exists() else source/name;raw=path.read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':h.sha(raw)})
    write(PROTOCOL,{'kind':'axone_main_evaluation_contract','schema_version':1,'protocol_id':'P6-main-axone-evaluation-v3',
        'runtime_execution_allowed':True,'test_target':'Test_PulseLib_StorageComponents','source_records':records,
        'expected_test_ids':['P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+k for k in sorted(originals)],
        'bound_condition_ids':bound,'one_guarded_condition_per_process_required':True,'maximum_evaluation_windows':317,
        'admission_evidence':admission_evidence,'admission_manifest_sha256':admitted['manifest']['sha256'],
        'full_matrix_execution_allowed':False,'group_execution_allowed':group_admission is not None,
        'maximum_native_workers':10 if group_admission is not None else 1,
        'group_resource_profile':group_admission and 'main-evaluation-ten-native-1GiB-v1',
        'models_executed_by_binder':False,'scientific_result':None})
    return {'kind':'main_axone_evaluation_binding','bound_conditions':len(bound),'unbound_conditions':260-len(bound),
            'generated_files':len(bound)+2,'models_executed':False,'resource_limits':limits}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','objects-root','data-root','admission-pointer','capacity-directory','output-root'):
        p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--root-commit',required=True);p.add_argument('--training-native-pointer',type=Path,action='append',default=[])
    p.add_argument('--training-analysis-pointer',type=Path,action='append',default=[])
    p.add_argument('--recovery-analysis-pointer',type=Path);p.add_argument('--group-control-pointer',type=Path)
    p.add_argument('--retained-payload-parents',action='store_true');a=p.parse_args()
    h.need(len(a.training_native_pointer)==len(a.training_analysis_pointer),'main_eval_binding_parent_pair_count')
    print(json.dumps(bind(a.source_root.resolve(),a.objects_root.resolve(),a.root_commit,a.data_root.resolve(),
        a.admission_pointer.resolve(),list(zip(a.training_native_pointer,a.training_analysis_pointer)),
        a.capacity_directory.resolve(),a.output_root.resolve(),recovery_analysis_pointer=a.recovery_analysis_pointer,
        group_control_pointer=a.group_control_pointer,retained_payload_parents=a.retained_payload_parents)))


if __name__=='__main__':main()
