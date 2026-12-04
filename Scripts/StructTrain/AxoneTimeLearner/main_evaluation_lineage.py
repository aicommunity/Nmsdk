"""Resolve real sealed main Train/P6 provenance; never execute a model."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
import re
from pathlib import Path,PurePosixPath
import shutil
import sys
import xml.etree.ElementTree as ET

ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def need(value,reason):
    if not value:raise RuntimeError(reason)


def read(path):return json.loads(Path(path).read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def member(root,name):
    need(isinstance(name,str) and name and '\\' not in name and ':' not in name and
        not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts,'main_eval_member_path')
    value=(root/name).resolve(strict=True);need(value.is_relative_to(root),'main_eval_member_escape');return value


def checked_status(status,native):
    if native:
        evidence=status.get('process_evidence',{})
        need(status.get('role')=='native' and status.get('complete') is True and status.get('native_checks_passed') is True and
            status.get('validity')=='valid' and status.get('process_closure')=='bound_windows_job_closed' and
            evidence.get('runtime_provenance')=='loaded_files_captured' and evidence.get('cooperative_capture')=='completed',
            'main_eval_closed_captured_native_required')
    else:
        need(status.get('role')=='analysis' and status.get('analysis_complete') is True,'main_eval_completed_analysis_required')


def verified_pointer(data,path,seal,native):
    path=Path(path).resolve(strict=True);need(path.is_relative_to(data/'Seals'),'main_eval_pointer_outside_seals')
    with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,verify_pointer=path,
        maximum_bytes=64*1024**3,maximum_files=1000000))
    pointer=read(path);checked_status(pointer['status'],native);return pointer


def native_case(data,path,seal,phase,case_id=None):
    need(phase in ('training','evaluation'),'main_eval_unknown_native_phase')
    pointer=verified_pointer(data,path,seal,True);gate=member(data,pointer['attempt_relative'])
    result=read(gate/'result.json');protocol=read(gate/'source-protocol.json')
    prefix=('P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/' if phase=='training' else
            'P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/')
    kind='axone_main_training_contract' if phase=='training' else 'axone_main_evaluation_contract'
    protocols=('P4-main-axone-training-v2','P4-main-axone-training-v3') if phase=='training' else ('P6-main-axone-evaluation-v3',)
    selected=result.get('selected_test_id')
    need(result.get('complete') is True and result.get('native_checks_passed') is True and result.get('expected_cases')==1 and
        protocol.get('kind')==kind and protocol.get('protocol_id') in protocols and protocol.get('runtime_execution_allowed') is True and
        isinstance(selected,str) and selected.startswith(prefix) and selected in protocol['expected_test_ids'],'main_eval_wrong_native_scope')
    actual_id=selected[len(prefix):]
    need(actual_id and '/' not in actual_id and '\\' not in actual_id and '..' not in actual_id and
        (case_id is None or actual_id==case_id),'main_eval_native_case_mismatch')
    tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    need(len(tests)==1 and tests[0].get('status')=='run' and tests[0].get('result')=='completed' and
        not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')) and
        tests[0].get('classname')+'.'+tests[0].get('name')==selected,'main_eval_native_xml_scope')
    if (gate/'external-inputs.bundle.json').exists():
        from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify_gate
        verify_gate(gate)
    return {'pointer':pointer,'pointer_path':Path(path).resolve(strict=True),'gate':gate,'protocol':protocol,'case_id':actual_id}


def checked_source(native):
    runtime=read(native['gate']/'runtime.json');source=Path(runtime['windows_source_root']).resolve(strict=True)
    need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')),'main_eval_frozen_sdk_scope')
    declared={}
    for record in native['protocol']['source_records']:
        name=record['workspace_path'];need(name not in declared,'main_eval_duplicate_source')
        raw=member(source,name).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'main_eval_source_changed')
        declared[name]=record
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    if shutil.which('git') is None and git.is_file():os.environ['PATH']=str(git.parent)+os.pathsep+os.environ.get('PATH','')
    sys.path.insert(0,str(source))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    need(source_closure(source)==runtime['source_closure'],'main_eval_frozen_source_closure_changed')
    return source,declared


def source_document(source,declared,record):
    name=record['workspace_path'];need(declared.get(name)==record,'main_eval_unregistered_source_document')
    return read(member(source,name))


def training_analysis(data,path,seal,parent):
    pointer=verified_pointer(data,path,seal,False);folder=member(data,pointer['attempt_relative']);result=read(folder/'result.json')
    need(result.get('kind')=='axone_main_training_analysis' and result.get('analysis_complete') is True and
        result.get('native_execution_verified') is True and result.get('classification_evaluated') is False and
        result.get('case_id')==parent['case_id'] and result.get('input_manifest_sha256')==parent['pointer']['manifest']['sha256'] and
        result['source_domain']['scope']=='main_axone_v2' and result['source_domain']['id']==parent['case_id'] and
        result['training']['case']==parent['case_id'],'main_eval_wrong_training_analysis_scope')
    source,declared=checked_source(parent);name=SCRIPTS+'Analyze-Server15MainTraining.py'
    need(name in declared,'main_eval_training_analysis_producer_not_declared')
    if 'auxiliary_analysis_producer' in result:
        verify_auxiliary_analysis(source,parent,result)
    else:
        need(result['producer_sha256']==sha((source/name).read_bytes()),'main_eval_training_analysis_producer_changed')
    return {'pointer':pointer,'pointer_path':Path(path).resolve(strict=True),'folder':folder,'result':result,'source':source,'declared':declared}


def verify_auxiliary_analysis(source,parent,result):
    """Verify a published auxiliary reader; never substitute its producer hash."""
    aux=result['auxiliary_analysis_producer'];name=SCRIPTS+'Analyze-Server15MainTraining.py'
    need(aux.get('kind')=='axone_main_auxiliary_analysis_producer' and aux.get('schema_version')==1 and
        aux.get('workspace_path')==name and aux.get('sha256')==result['producer_sha256'] and
        aux.get('original_native_protocol_modified') is False and aux.get('original_failure_promoted') is False,
        'main_eval_auxiliary_analysis_scope')
    need(all(isinstance(aux.get(k),str) and re.fullmatch('[0-9a-f]{40}',aux[k]) for k in ('root_commit','registration_bin_commit')),
        'main_eval_auxiliary_exact_commits_required')
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    import subprocess
    def published(repo,commit,path):return subprocess.check_output([git,'-C',str(repo),'show',commit+':'+path],creationflags=0x08000000)
    producer=published(source,aux['root_commit'],name)
    need(len(producer)==aux['bytes'] and sha(producer)==aux['sha256'],'main_eval_auxiliary_analysis_producer_changed')
    registration_name='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/reader-dependency-registration/e050760b-canonical-v1.json'
    need(aux['registration_workspace_path']==registration_name,'main_eval_auxiliary_registration_path')
    raw=published(source/'Bin',aux['registration_bin_commit'],registration_name);registration=json.loads(raw)
    need(len(raw)==aux['registration_bytes'] and sha(raw)==aux['registration_sha256'] and
        registration['compiled_root_commit']=='e050760b62cd60c53e6b5825ca2ebc2e5ec919af' and
        read(parent['gate']/'runtime.json')['source_closure']['root']['head']==registration['compiled_root_commit'] and
        registration['dependency']==aux['dependency'] and registration['native_protocol_modified'] is False and
        registration['original_reader_failure_promoted'] is False and registration['models_executed_by_registration'] is False and
        registration['scientific_inputs_changed'] is False,'main_eval_auxiliary_registration_changed')
    dependency=aux['dependency'];codec=SCRIPTS+'Analyze-Server15CanonicalStudy.py'
    need(dependency['workspace_path']==codec and codec not in {r['workspace_path'] for r in parent['protocol']['source_records']},
        'main_eval_auxiliary_unexpected_missing_dependency')
    code=published(source,registration['compiled_root_commit'],codec)
    need(code==(source/codec).read_bytes() and len(code)==dependency['bytes'] and sha(code)==dependency['sha256'],
        'main_eval_auxiliary_frozen_dependency_changed')
    return aux


def bound_pointer(data,record,actual):
    path=member(data,record['archive_relative'])
    need(path==actual['pointer_path'] and sha(path.read_bytes())==record['sha256'] and
        actual['pointer']['manifest']['sha256']==record['manifest_sha256'],'main_eval_bound_pointer_changed')


def bound_payload(data,record,folder,artifact,codec):
    path=member(data,record['data_relative_path'])
    need(path==folder/artifact['path'] and all(record[k]==artifact[k] for k in
        ('encoding','stored_bytes','stored_sha256','raw_bytes','raw_sha256')),'main_eval_parent_payload_binding_changed')
    return codec.payload(folder,artifact)
