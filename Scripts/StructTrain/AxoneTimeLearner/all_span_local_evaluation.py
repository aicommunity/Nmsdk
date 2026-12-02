"""Declare and bind P6 for all fifty real P5 outcomes; no fabricated parents."""
from __future__ import annotations
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import struct
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h
from main_capacity import DiskCapacity,record
from main_execution_budget import evaluation_resource_limits

BASE=h.BASE;SCRIPTS=h.SCRIPTS;SPANS=(25,50,100,200,480)
TRAIN=BASE+'P5/all-spans-local-m4-source-v1/'
SOURCE=BASE+'P6/all-spans-local-m4-evaluation-source-v5/'
RUNTIME=BASE+'P6/all-spans-local-m4-evaluation-v5/'
PROTOCOL='P6-all-spans-local-m4-evaluation-v5'
RECOVERY={'implementation_revision':'bounded-coordinator-memory-v5',
    'previous_protocol_id':'P6-all-spans-local-m4-evaluation-v4',
    'previous_group_seal':'local-p6-group-matrix-e61b9117-execution-01',
    'previous_group_manifest_sha256':'c578ad1d516cf778f6787e6c20c1a2221662a6878ac4998a0658dc5d44b5e29d',
    'preserved_prefix_seal':'p6-prefix-e61b9117-preserve-01',
    'preserved_prefix_manifest_sha256':'1ea7c888c291e68e05e4ed5120fdba794c7a260e76024a65052ec585eb010c1f',
    'interruption_reason':'coordinator_private_commit_threshold','cancelled_worker_cases':10,
    'previous_native_result_complete':False,'previous_independent_evaluation_audit_complete':False,
    'historical_calibration_analysis_manifest_sha256':'f9408dc14bf277ebc31341905424a5f00c40f098560ec874c30f187a4aac6061',
    'previous_test_started':True,'previous_claims_retained':True,
    'fresh_calibration_required':True,'previous_calibration_counted_as_new_execution':False,
    'repeat_training':False,'scientific_design_changed':False}
SOURCE_KIND='axone_all_spans_local_m4_evaluation_source_configuration'
RUNTIME_KIND='axone_all_spans_local_m4_evaluation_condition'
TEST_PREFIX='P6AllSpansLocalM4/AxoneLocalM4Evaluation.ImportsCalibratesAndEvaluatesEveryDeclaredOutcome/'
PLAN_TESTS=('DeclaresExactlyFiftyCasesAndMatchingFiveCorpora','SourceDeclarationsCannotBeExecuted',
    'TrueFlagDoesNotTurnASourceDeclarationIntoARuntimeCondition','RejectsChangedSpanAndCopiedInputVector',
    'RejectsUnboundRuntimeProjectionBeforeNetworkConstruction')
OWN=[SCRIPTS+n for n in ('all_span_local_evaluation.py','Prepare-Server15AllSpanEvaluationSource.py',
    'p5_reader_registration.py','Test-Server15P5ReaderRegistration.py',
    'Analyze-Server15AllSpanLocalEvaluation.py','Analyze-Server15AllSpanLocalEvaluationSummary.py',
    'run_all_span_local_evaluation_case.py','main_evaluation_claim.py',
    'main_evaluation_lineage.py','main_evaluation_audit.py','main_training_audit.py','main_capacity.py','main_execution_budget.py',
    'bind_main_axone_training.py','Analyze-Server15CanonicalStudy.py','Analyze-Server15LocalM4Study.py',
    'Run-Server15NativeGate.py','Seal-Server15Attempt.py')]
OWN += ['Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp','Tests/Integration/Support/AxoneLocalEvaluationPlan.h',
        'Tests/Integration/Support/AxoneStudyArtifacts.h','Tests/Integration/Support/ConsoleLikeInit.h','Tests/Integration/Libraries/CMakeLists.txt',
        'Tests/Integration/Support/AxoneJsonIdentitySnapshot.h',
        'Tests/Integration/Support/AxoneEvaluationLineage.h',
        'Docs/StructTrain/AxoneTimeLearner/AllSpansLocalM4EvaluationProtocol.ru.md']
OWN += [SCRIPTS+n for n in ('Validate-Server15AllSpanLocalEvaluationAdmission.ps1','Launch-Server15AllSpanLocalEvaluationAdmission.ps1')]
OWN += [SCRIPTS+n for n in ('run_all_span_local_evaluation_pipeline.py','test_local_evaluation_pipeline.py',
    'windows_owned_worker.py','windows_worker_probe.py','test_windows_owned_worker.py')]
OWN += ['Scripts/StructTrain/TimeLearner/windows_process.py','Docs/StructTrain/AxoneTimeLearner/LocalEvaluationPipelineProtocol.ru.md']
OWN += [SCRIPTS+n for n in ('run_all_span_local_evaluation_batch.py','test_local_evaluation_batch.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/LocalEvaluationMatrixProtocol.ru.md']
OWN += [SCRIPTS+'native_input_bundle.py','Docs/StructTrain/AxoneTimeLearner/LocalEvaluationSharedProfile.ru.md']
OWN += [SCRIPTS+n for n in ('local_evaluation_group_admission.py','test_local_evaluation_group_admission.py',
    'main_group_admission.py','main_training_claim.py','native_group_admission.py','windows_group_reservation.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/LocalEvaluationGroupAdmissionProtocol.ru.md',
        'Scripts/StructTrain/TimeLearner/runtime.py']
OWN += [SCRIPTS+n for n in ('local_evaluation_group_state.py','run_local_evaluation_native_group.py',
    'run_local_evaluation_group_batch.py','test_local_evaluation_native_groups.py','windows_group_coordinator.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/LocalEvaluationNativeGroupsProtocol.ru.md']
OWN += [SCRIPTS+n for n in ('local_evaluation_group_publication.py','test_local_evaluation_group_publication.py',
    'Validate-Server15LocalEvaluationGroups.ps1','Launch-Server15LocalEvaluationGroups.ps1','main_group_matrix_publication.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/LocalEvaluationGroupControllerProtocol.ru.md']
OWN += [SCRIPTS+'test_local_evaluation_json_recovery.py',
        'Docs/StructTrain/AxoneTimeLearner/LocalEvaluationJsonRecoveryProtocol.ru.md']
OWN += [SCRIPTS+'Prepare-Server15P6MemoryRecovery.py',
        'Docs/StructTrain/AxoneTimeLearner/P6MemoryRecoveryProtocol-20261202.ru.md']
OWN += [SCRIPTS+'Prepare-Server15LineageEvaluationRecovery.py',
        'Docs/StructTrain/AxoneTimeLearner/LocalEvaluationLineageRecoveryProtocol.ru.md']

def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def source_record(root,name):
    raw=h.member(root,name).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':h.sha(raw)}
def write(files,root,name,value):
    raw=encoded(value);h.need(len(raw)<=1024**2 and name not in files,'local_eval_output_size_or_duplicate')
    path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files[name]=raw
def doubles(values):
    h.need(isinstance(values,list) and len(values)==4,'local_eval_four_values_required')
    return [struct.pack('>d',v) for v in values]

def validate(c,training,corpus,source=False):
    h.need(c.get('implementation_recovery')==RECOVERY,'local_eval_recovery_lineage_changed')
    h.need(c['kind']==(SOURCE_KIND if source else RUNTIME_KIND) and c['runtime_execution_allowed'] is (not source),
           'local_eval_configuration_scope')
    span=c['span_ms'];h.need(type(span) is int and span in SPANS and span==training['span_ms']==corpus['nominal_span_ms'] and
        c['id']==training['id'] and re.fullmatch('span'+str(span)+r'_[a-z_]+',c['id']),'local_eval_duration_or_case')
    h.need(all(c[k]==training[k] for k in ('method','role','plasticity_enabled')) and c['schema_version']==1 and
        c['frequency_hz']==training['frequency_hz']==corpus['frequency_hz']==20000 and c['end_tick']==training['end_tick']==30000,
        'local_eval_training_factors_or_clock')
    for key,target in (('source_isi_s','isi_s'),('expected_source_ticks','expected_source_ticks')):
        h.need(doubles(c[key])==doubles(training[key])==doubles(corpus['target'][target]),'local_eval_exact_input_changed')
    h.need(len(corpus['calibration_foils'])==16 and len(corpus['independent_test_foils'])==256 and len(corpus['historical_matrix'])==8 and
        c['maximum_calibration_presentations']==51 and c['test_windows']==257 and c['historical_windows']==8 and
        c['cold_target_replay_windows']==1 and c['minimum_threshold']==1e-9 and c['maximum_threshold']==1. and
        c['evaluate_failed_training_as_diagnostic'] is True and c['test_used_for_selection'] is False and
        c['training_attestation_transferred'] is False,'local_eval_selection_or_windows')
    h.need(c['response_window']=={'anchor':'last_stimulus','begin_offset_s':0.,'end_offset_s':None,'reject_target_outside_window':True},
           'local_eval_response_window')
    if source:h.need(c['training_inputs_record'] is None and c['training_condition_record'] is None and c['training_condition_sha256'] is None,
                     'local_eval_source_has_no_parent_data')
    else:h.need(isinstance(c['training_inputs_record'],dict) and isinstance(c['training_condition_record'],dict) and
                re.fullmatch('[0-9a-f]{64}',c['training_condition_sha256']),'local_eval_bound_training_required')

def source_projection(config):
    """Remove only declared runtime bindings; all design fields must survive."""
    projected=deepcopy(config)
    for name in ('source_prototype_record','binding_source_commit','execution_limits','resource_forecast_basis',
                 'capacity_policy','dispatch_claim_directory','declaration_admission','external_data_inputs',
                 'binding_version','group_resource_profile','group_control_admission'):
        projected.pop(name,None)
    projected.update(kind=SOURCE_KIND,runtime_execution_allowed=False,training_condition_record=None,
                     training_condition_sha256=None,training_inputs_record=None)
    return projected

def runtime_configuration(source,config,declared=None):
    def document(record0):
        if declared is not None:return h.source_document(source,declared,record0)
        h.need(source_record(source,record0['workspace_path'])==record0,'local_eval_runtime_document_changed')
        return h.read(h.member(source,record0['workspace_path']))
    prototype=document(config['source_prototype_record'])
    h.need(source_projection(config)==prototype,'local_eval_runtime_design_changed_since_declaration')
    original=document(config['training_source_configuration_record']);corpus=document(config['corpus_record'])
    validate(prototype,original,corpus,True);validate(config,original,corpus)
    inputs=document(config['training_inputs_record']);training=document(config['training_condition_record'])
    span=config['span_ms'];ids=[r['id'] for r in inputs['cases']]
    h.need(inputs['kind']=='axone_all_spans_local_m4_evaluation_inputs' and inputs['schema_version']==1 and
        inputs['parent_analysis_complete'] is True and inputs['span_ms']==span and
        inputs['training_protocol_id']==f'P5-all-spans-local-m4-training-span{span}-v1' and
        len(ids)==len(set(ids))==10 and config['id'] in ids and
        all(re.fullmatch('span'+str(span)+r'_[a-z_]+',name) for name in ids) and
        inputs['corpus_sha256']==config['corpus_sha256']==config['corpus_record']['canonical_lf_sha256'],
        'local_eval_runtime_inputs_scope_changed')
    h.need(h.sha((source/config['training_condition_record']['workspace_path']).read_bytes())==config['training_condition_sha256'],
           'local_eval_runtime_training_condition_changed')
    return {'prototype':prototype,'original':original,'corpus':corpus,'inputs':inputs,'training':training}

def require_runtime_dependencies(config,declared):
    for field in ('source_prototype_record','training_source_configuration_record','corpus_record','training_inputs_record','training_condition_record'):
        record0=config[field]
        h.need(isinstance(record0,dict) and declared.get(record0['workspace_path'])==record0,
               'local_eval_named_runtime_dependency_missing:'+field)

def source_names(root):
    manifest=h.read(root/(TRAIN+'manifest.json'))
    names=set(OWN)|{TRAIN+'manifest.json'}
    names.update(row['workspace_path'] for row in manifest['conditions'])
    names.update(BASE+f'P6/main-inputs-v1/span{s}_f20000.json' for s in SPANS)
    return sorted(names)

def generate(root,output):
    h.need(not output.exists(),'local_eval_fresh_source_output_required');output.mkdir(parents=True)
    manifest=h.read(root/(TRAIN+'manifest.json'));cases=manifest['conditions']
    h.need(manifest['runtime_execution_allowed'] is False and len(cases)==len({c['id'] for c in cases})==50 and
           Counter(c['span_ms'] for c in cases)==Counter({s:10 for s in SPANS}),'local_eval_source_fifty_required')
    files={};records=[]
    for row in cases:
        name=row['workspace_path'];training=h.read(root/name);span=training['span_ms']
        h.need(record(root/name)=={k:row[k] for k in ('bytes','sha256')},'local_eval_training_source_changed')
        corpus_name=BASE+f'P6/main-inputs-v1/span{span}_f20000.json';corpus=h.read(root/corpus_name)
        c={'kind':SOURCE_KIND,'schema_version':1,'implementation_recovery':deepcopy(RECOVERY),
           'id':training['id'],'span_ms':span,'method':training['method'],
           'role':training['role'],'plasticity_enabled':training['plasticity_enabled'],'runtime_execution_allowed':False,
           'frequency_hz':20000,'end_tick':30000,'M':4,'source_isi_s':training['source_isi_s'],
           'expected_source_ticks':training['expected_source_ticks'],'archive_id':training['archive_id'],'data_root':training['data_root'],
           'training_source_configuration_record':source_record(root,name),'training_condition_record':None,
           'training_condition_sha256':None,'training_inputs_record':None,
           'training_inputs_workspace_path':RUNTIME+f'inputs/span{span}.json',
           'corpus_record':source_record(root,corpus_name),'corpus_workspace_path':corpus_name,'corpus_sha256':h.sha((root/corpus_name).read_bytes()),
           'maximum_calibration_presentations':51,'minimum_threshold':1e-9,'maximum_threshold':1.,
           'response_window':{'anchor':'last_stimulus','begin_offset_s':0.,'end_offset_s':None,'reject_target_outside_window':True},
           'test_windows':257,'historical_windows':8,'cold_target_replay_windows':1,'test_used_for_selection':False,
           'evaluate_failed_training_as_diagnostic':True,'training_attestation_transferred':False,'models_executed':False,'scientific_result':None}
        validate(c,training,corpus,True);path=SOURCE+training['id']+'.json';write(files,output,path,c);records.append(source_record(output,path))
    write(files,output,SOURCE+'manifest.json',{'kind':'axone_all_spans_local_m4_evaluation_source_manifest','schema_version':1,
        'runtime_execution_allowed':False,'condition_count':50,'spans_ms':list(SPANS),'condition_records':records,
        'required_real_training_batches':5,'maximum_evaluation_windows_per_condition':317,'maximum_evaluation_windows':15850,
        'models_executed':False,'scientific_result':None})
    names=source_names(root)+list(files);declared=[]
    for name in sorted(set(names)):declared.append(source_record(output if name in files else root,name))
    common={'schema_version':1,'test_target':'Test_PulseLib_StorageComponents','source_records':declared,
            'condition_count':50,'spans_ms':list(SPANS),'models_executed':False,'scientific_result':None}
    write(files,output,BASE+'protocols/P6-all-spans-local-m4-evaluation-source-v5.json',dict(common,
        kind='axone_all_spans_local_m4_evaluation_source_declaration',protocol_id='P6-all-spans-local-m4-evaluation-source-v5',
        runtime_execution_allowed=False,expected_test_ids=[TEST_PREFIX+c['id'] for c in cases],
        maximum_evaluation_windows_per_condition=317,maximum_evaluation_windows=15850,full_matrix_execution_allowed=False))
    write(files,output,BASE+'protocols/P6-all-spans-local-m4-evaluation-admission-v5.json',dict(common,
        kind='axone_all_spans_local_m4_evaluation_admission_contract',protocol_id='P6-all-spans-local-m4-evaluation-admission-v5',
        runtime_execution_allowed=True,model_calculate_called_by_tests=False,scope='declaration_decoder_only_no_model_calculation',
        expected_test_ids=['AxoneAllSpanEvaluationPlan.'+name for name in PLAN_TESTS],maximum_wall_seconds=600,
        maximum_memory_bytes=4*1024**3,maximum_expected_primary_bytes=128*1024**2))
    return files

def parent(data,native_path,analysis_path,cold_path,seal):
    """Resolve one actual closed eleven-case P5 batch and its independent reader."""
    pointer=h.verified_pointer(data,native_path,seal,True);gate=h.member(data,pointer['attempt_relative'])
    protocol=h.read(gate/'source-protocol.json');verdict=h.read(gate/'result.json')
    h.need(protocol['kind']=='axone_all_spans_local_m4_span_training_contract' and protocol['span_ms'] in SPANS and
        protocol['protocol_id']==f"P5-all-spans-local-m4-training-span{protocol['span_ms']}-v1" and
        verdict['expected_cases']==11 and verdict['selected_test_id'] is None,'local_eval_real_full_span_training_required')
    tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    h.need(len(tests)==11 and {t.get('classname')+'.'+t.get('name') for t in tests}==set(protocol['expected_test_ids']) and
        all(t.get('status')=='run' and t.get('result')=='completed' and not list(t.iter('failure')) and not list(t.iter('skipped')) for t in tests),
        'local_eval_parent_xml_inventory')
    native={'pointer':pointer,'pointer_path':Path(native_path).resolve(strict=True),'gate':gate,'protocol':protocol}
    source,declared=h.checked_source(native);runtime=h.read(gate/'runtime.json')
    ap=h.verified_pointer(data,analysis_path,seal,False);analysis_folder=h.member(data,ap['attempt_relative']);analysis=h.read(analysis_folder/'result.json')
    h.need(analysis['kind']=='axone_all_spans_local_m4_training_analysis' and analysis['analysis_complete'] is True and
        analysis['span_ms']==protocol['span_ms'] and analysis['native_cases']==11 and len(analysis['conditions'])==10 and
        analysis['native_manifest_sha256']==pointer['manifest']['sha256'] and analysis['native_pointer_sha256']==record(native_path)['sha256'] and
        analysis['source_closure']==runtime['source_closure'] and analysis['calibration_and_test_executed'] is False,
        'local_eval_parent_analysis_scope_or_producer')
    from p5_reader_registration import validate_reader_provenance
    reader=validate_reader_provenance(analysis,analysis_folder,source,runtime['source_closure'],record(native_path)['sha256'])
    cp=h.verified_pointer(data,cold_path,seal,False);cold=h.read(h.member(data,cp['attempt_relative'])/'result.json')
    h.need(cold['kind']=='axone_all_spans_local_m4_initialization_analysis' and cold['analysis_complete'] is True and cold['native_cases']==50 and
        cold['construction_coverage']=={str(s):10 for s in SPANS} and cold['source_closure']==runtime['source_closure'] and
        analysis['cold_analysis_pointer_sha256']==record(cold_path)['sha256'],'local_eval_parent_cold_fifty_required')
    h.need({r['id'] for r in analysis['conditions']}=={s.rsplit('/',1)[-1] for s in protocol['expected_test_ids'] if s.startswith('P5AllSpansLocalM4/')},
           'local_eval_parent_scientific_inventory')
    return {'span':protocol['span_ms'],'native':native,'analysis_pointer':ap,'analysis_path':Path(analysis_path).resolve(strict=True),
            'analysis_folder':analysis_folder,'analysis':analysis,'source':source,'cold_path':Path(cold_path).resolve(strict=True),
            'cold_pointer':cp,'reader_provenance':reader}

def pointer_record(data,path,pointer):
    return {'archive_relative':Path(path).resolve(strict=True).relative_to(data).as_posix(),**record(path),'manifest_sha256':pointer['manifest']['sha256']}

def training_entry(data,parent0,case_id,codec):
    folder=parent0['native']['gate']/'native-gate/native/AxoneAllSpansLocalM4'/case_id;study=h.read(folder/'study.json')
    h.need(study['complete'] is True and study['id']==case_id,'local_eval_parent_study_incomplete')
    artifacts={r['path']:r for r in study['artifacts']}
    h.need(len(artifacts)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*artifacts},'local_eval_parent_artifact_inventory')
    def payload(name):
        keys=[k for k in (name,name+'.zlib') if k in artifacts];h.need(len(keys)==1,'local_eval_parent_missing_payload:'+name)
        r=artifacts[keys[0]];raw=codec.payload(folder,r)
        return raw,dict(r,data_relative_path=(folder/r['path']).relative_to(data).as_posix())
    condition_raw,_=payload('condition.json');condition=json.loads(condition_raw)
    archive_raw,archive=payload('evaluation-source-archive.json');report_raw,report=payload('training.json');trained=json.loads(report_raw)
    rows=[r for r in parent0['analysis']['conditions'] if r['id']==case_id];h.need(len(rows)==1,'local_eval_parent_missing_condition');checked=rows[0]
    network=json.loads(archive_raw)
    h.need(type(trained['training_complete']) is bool and trained['training_complete'] is checked['exact'] and trained['state']==checked['state'] and
        trained['actual_presentations']==checked['presentations']==study['training_presentations'] and
        network['training_attested'] is False and network['dynamic_checkpoint'] is False and
        network['lineage']['training_report_sha256']==h.sha(report_raw),'local_eval_parent_outcome_or_archive_changed')
    entry={'id':case_id,'method':condition['method'],'role':condition['role'],'plasticity_enabled':condition['plasticity_enabled'],
        'condition_sha256':h.sha(condition_raw),'training_complete':trained['training_complete'],'training_state':trained['state'],
        'training_presentations':trained['actual_presentations'],'archive':archive,'training_report':report}
    return {'entry':entry,'condition':condition,'condition_raw':condition_raw,'archive_raw':archive_raw,'report_raw':report_raw}

def admission(source,objects,commit,data,path,seal):
    pointer=h.verified_pointer(data,path,seal,True);folder=h.member(data,pointer['attempt_relative'])
    protocol=h.read(folder/'source-protocol.json');verdict=h.read(folder/'result.json');expected={'AxoneAllSpanEvaluationPlan.'+n for n in PLAN_TESTS}
    h.need(protocol['kind']=='axone_all_spans_local_m4_evaluation_admission_contract' and
        protocol['protocol_id']=='P6-all-spans-local-m4-evaluation-admission-v5' and protocol['model_calculate_called_by_tests'] is False and
        verdict['expected_cases']==5 and verdict['selected_test_id'] is None and set(protocol['expected_test_ids'])==expected,
        'local_eval_full_five_case_declaration_admission_required')
    tests=list(ET.parse(folder/'native-gate/native.xml').iter('testcase'))
    h.need(len(tests)==5 and {t.get('classname')+'.'+t.get('name') for t in tests}==expected and
        all(t.get('status')=='run' and t.get('result')=='completed' and not list(t.iter('failure')) and not list(t.iter('skipped')) for t in tests),
        'local_eval_admission_xml')
    compared=set()
    for r in protocol['source_records']:
        name=r['workspace_path']
        if name.endswith(('.cpp','.h','.inc')) or name.endswith('CMakeLists.txt'):
            h.need(source_record(source,name)==r,'local_eval_admitted_cpp_changed:'+name);compared.add(name)
    h.need({'Tests/Integration/Support/AxoneLocalEvaluationPlan.h','Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'}.issubset(compared),
           'local_eval_admitted_decoder_missing')
    from bind_main_axone_training import git
    rt=h.read(folder/'runtime.json');trees={}
    for module in ('Libraries/Nmsdk-PulseLib','Rdk'):
        previous=rt['source_closure'][module]['head'];current=git(objects,'ls-tree',commit,module).split()[2]
        a,b=(git(objects/module,'rev-parse',head+'^{tree}') for head in (previous,current))
        h.need(a==b,'local_eval_admitted_library_tree_changed:'+module);trees[module]=a
    return pointer,trees

def bind(source,objects,commit,data,admission_path,pairs,cold_path,capacity_directory,output,*,ten_workers=False,control_root_commit=None):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',commit),'local_eval_binding_server_and_source')
    h.need(not output.exists() and len(pairs)==5,'local_eval_fresh_binding_and_five_parents_required')
    seal=h.load('all_span_eval_binding_archive',source/(SCRIPTS+'Seal-Server15Attempt.py'));data,marker,_=seal.root_identity(data,h.ARCHIVE)
    admitted,trees=admission(source,objects,commit,data,admission_path,seal)
    group_admission=None
    if ten_workers:
        sys.path.insert(0,str(source))
        from Scripts.StructTrain.AxoneTimeLearner import local_evaluation_group_admission as group
        from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as control
        h.need(isinstance(control_root_commit,str) and re.fullmatch('[0-9a-f]{40}',control_root_commit),
               'local_eval_new_compiled_control_required')
        group_admission=control._verify_control(data,source,commit,seal,
            data/'Seals'/('native-group-control-'+control_root_commit[:8]+'-analysis-01')/'pointer.archive.json',
            control_root_commit=control_root_commit)
    parents={}
    for native_path,analysis_path in pairs:
        item=parent(data,native_path,analysis_path,cold_path,seal)
        h.need(item['span'] not in parents,'local_eval_duplicate_duration_parent');parents[item['span']]=item
    h.need(set(parents)==set(SPANS),'local_eval_all_five_duration_parents_required')
    from bind_main_axone_training import cost_basis
    basis=cost_basis(seal,data);limits=evaluation_resource_limits(basis);pool=DiskCapacity(capacity_directory)
    h.need(Path(pool.capability['disk_root']).resolve(strict=True)==data and pool.capability['storage_id']==h.ARCHIVE and
           pool.capability['volume_serial']==marker['volume_serial'],'local_eval_capacity_volume')
    source_manifest=h.read(source/(SOURCE+'manifest.json'));prototypes={}
    for r in source_manifest['condition_records']:
        h.need(source_record(source,r['workspace_path'])==r,'local_eval_source_prototype_changed')
        c=h.read(source/r['workspace_path']);prototypes[c['id']]=(r,c)
    h.need(len(prototypes)==50 and {r['id'] for p in parents.values() for r in p['analysis']['conditions']}==set(prototypes),
           'local_eval_all_fifty_parent_outcomes_required')
    output.mkdir(parents=True);files={};inputs_records={};input_values={};resolved={}
    codec=h.load('all_span_eval_binding_codec',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    for span,p in parents.items():
        entries=[]
        for case_id in sorted(k for k,v in prototypes.items() if v[1]['span_ms']==span):
            item=training_entry(data,p,case_id,codec);resolved[case_id]=item;entries.append(item['entry'])
        corpus_name=BASE+f'P6/main-inputs-v1/span{span}_f20000.json'
        value={'kind':'axone_all_spans_local_m4_evaluation_inputs','schema_version':1,'span_ms':span,
            'training_protocol_id':p['native']['protocol']['protocol_id'],'parent_analysis_complete':True,
            'native_pointer_relative':p['native']['pointer_path'].relative_to(data).as_posix(),
            'analysis_pointer_relative':p['analysis_path'].relative_to(data).as_posix(),
            'native_pointer_sha256':record(p['native']['pointer_path'])['sha256'],'analysis_pointer_sha256':record(p['analysis_path'])['sha256'],
            'native_manifest_sha256':p['native']['pointer']['manifest']['sha256'],'analysis_manifest_sha256':p['analysis_pointer']['manifest']['sha256'],
            'cold_analysis_pointer':pointer_record(data,p['cold_path'],p['cold_pointer']),
            'corpus_sha256':h.sha((source/corpus_name).read_bytes()),'cases':entries,'models_executed':False}
        name=RUNTIME+f'inputs/span{span}.json';write(files,output,name,value)
        inputs_records[span]=source_record(output,name);input_values[span]=value
    configurations={};bound_values={}
    for case_id,(prototype_record,prototype) in sorted(prototypes.items()):
        span=prototype['span_ms'];p=parents[span];item=resolved[case_id];training=item['condition']
        original=h.read(source/prototype['training_source_configuration_record']['workspace_path']);projected=deepcopy(training)
        for name in ('runtime_contract_id','source_configuration_record','cold_initialization_reference','expected_teacher_front_ticks'):projected.pop(name)
        projected.update(kind=original['kind'],runtime_execution_allowed=False)
        h.need(projected==original,'local_eval_parent_inputs_changed_since_declaration')
        runtime_name=BASE+'P5/all-spans-local-m4-runtime-v1/'+case_id+'.json'
        h.need((source/runtime_name).read_bytes()==item['condition_raw'],'local_eval_published_training_runtime_changed')
        c=deepcopy(prototype);c.update(kind=RUNTIME_KIND,runtime_execution_allowed=True,
            training_condition_record=source_record(source,runtime_name),training_condition_sha256=h.sha(item['condition_raw']),
            training_inputs_record=inputs_records[span],source_prototype_record=prototype_record,binding_source_commit=commit,
            execution_limits=limits,resource_forecast_basis=basis,
            capacity_policy={'registry_directory':str(pool.directory),'capability_record':record(pool.directory/'capability.json')},
            dispatch_claim_directory=r'C:\Projects\nmsdk-axone-control\all-span-local-evaluation-claims-v1',
            declaration_admission=pointer_record(data,admission_path,admitted))
        paths=[('archive_marker',data/'archive.root.json'),('declaration_admission',admission_path),
            ('training_native_pointer',p['native']['pointer_path']),('training_analysis_pointer',p['analysis_path']),
            ('training_archive',data/item['entry']['archive']['data_relative_path']),
            ('training_report',data/item['entry']['training_report']['data_relative_path']),('training_analysis',p['analysis_folder']/'result.json')]
        c['external_data_inputs']=[{'name':name,'path':str(path),**record(path)} for name,path in paths]
        if ten_workers:
            c=group.apply_resource_profile(c,group_admission)
            control_path=Path(group_admission['control_pointer']['path'])
            c['external_data_inputs'].append({'name':'ten_worker_control', 'path':str(control_path),**record(control_path)})
        h.need(len({r['path'] for r in c['external_data_inputs']})==(8 if ten_workers else 7) and all(0<r['bytes']<=64*1024**2 for r in c['external_data_inputs']) and
               sum(r['bytes'] for r in c['external_data_inputs'])<=128*1024**2-4096,'local_eval_external_input_envelope')
        validate(c,original,h.read(source/c['corpus_workspace_path']));name=RUNTIME+case_id+'.json';write(files,output,name,c)
        configurations[case_id]=source_record(output,name);bound_values[case_id]=c
    write(files,output,RUNTIME+'conditions.json',{'kind':'axone_all_spans_local_m4_evaluation_index','schema_version':1,
        'runtime_execution_allowed':True,'protocol_id':PROTOCOL,'configurations':configurations,'bound_condition_ids':sorted(configurations),
        'training_inputs_records':{str(k):v for k,v in inputs_records.items()},'models_executed':False})
    names=source_names(source)+[r['workspace_path'] for r in source_manifest['condition_records']]+[SOURCE+'manifest.json']+list(files)
    names += [BASE+'P5/all-spans-local-m4-runtime-v1/'+case_id+'.json' for case_id in configurations]
    records=[source_record(output if name in files else source,name) for name in sorted(set(names))]
    declared={r['workspace_path']:r for r in records}
    for c in bound_values.values():require_runtime_dependencies(c,declared)
    write(files,output,BASE+'protocols/'+PROTOCOL+'.json',{'kind':'axone_all_spans_local_m4_evaluation_contract','schema_version':1,
        'protocol_id':PROTOCOL,'runtime_execution_allowed':True,'test_target':'Test_PulseLib_StorageComponents','source_records':records,
        'expected_test_ids':[TEST_PREFIX+k for k in sorted(configurations)],'bound_condition_ids':sorted(configurations),
        'one_guarded_condition_per_process_required':True,'full_matrix_execution_allowed':False,'maximum_evaluation_windows':317,
        'declaration_admission_manifest_sha256':admitted['manifest']['sha256'],'production_library_trees':trees,
        'models_executed_by_binder':False,'scientific_result':None})
    return files

def bound_admission(source,objects,commit,data,record0,seal):
    path=h.member(data,record0['archive_relative']);pointer,trees=admission(source,objects,commit,data,path,seal)
    h.need(pointer_record(data,path,pointer)==record0,'local_eval_bound_admission_changed')
    return pointer,trees

def evaluation_case(data,path,seal):
    pointer=h.verified_pointer(data,path,seal,True);gate=h.member(data,pointer['attempt_relative']);verdict=h.read(gate/'result.json')
    if (gate/'external-inputs.bundle.json').exists():
        from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify_gate
        verify_gate(gate)
    protocol=h.read(gate/'source-protocol.json');selected=verdict['selected_test_id']
    h.need(protocol['kind']=='axone_all_spans_local_m4_evaluation_contract' and protocol['protocol_id']==PROTOCOL and
        protocol['runtime_execution_allowed'] is True and verdict['expected_cases']==1 and isinstance(selected,str) and selected.startswith(TEST_PREFIX) and
        selected in protocol['expected_test_ids'],'local_eval_one_actual_evaluation_required')
    case_id=selected[len(TEST_PREFIX):];h.need(re.fullmatch(r'span(?:25|50|100|200|480)_[a-z_]+',case_id),'local_eval_native_case_identity')
    tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    h.need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==selected and tests[0].get('status')=='run' and
        tests[0].get('result')=='completed' and not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')),'local_eval_one_actual_xml_case')
    return {'pointer':pointer,'pointer_path':Path(path).resolve(strict=True),'gate':gate,'protocol':protocol,'case_id':case_id}

def main():
    p=argparse.ArgumentParser(description=__doc__);commands=p.add_subparsers(dest='command',required=True)
    source_command=commands.add_parser('source');source_command.add_argument('--source-root',type=Path,required=True)
    source_command.add_argument('--output-root',type=Path,required=True)
    binding=commands.add_parser('bind')
    for name in ('source-root','objects-root','data-root','admission-pointer','cold-analysis-pointer','capacity-directory','output-root'):
        binding.add_argument('--'+name,type=Path,required=True)
    binding.add_argument('--root-commit',required=True)
    binding.add_argument('--ten-workers',action='store_true')
    binding.add_argument('--control-root-commit')
    binding.add_argument('--training-native-pointers',type=Path,nargs=5,required=True)
    binding.add_argument('--training-analysis-pointers',type=Path,nargs=5,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True;h.need(socket.gethostname().upper()=='AQUA3060','server15_required')
    if a.command=='source':files=generate(a.source_root.resolve(strict=True),a.output_root.resolve())
    else:files=bind(a.source_root.resolve(strict=True),a.objects_root.resolve(strict=True),a.root_commit,
        a.data_root.resolve(strict=True),a.admission_pointer.resolve(strict=True),list(zip(a.training_native_pointers,a.training_analysis_pointers)),
        a.cold_analysis_pointer.resolve(strict=True),a.capacity_directory.resolve(strict=True),a.output_root.resolve(),
        ten_workers=a.ten_workers,control_root_commit=a.control_root_commit)
    print(json.dumps({'files':len(files),'models_executed':False,'runtime_binding_created':a.command=='bind'}))

if __name__=='__main__':main()
