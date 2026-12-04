"""Bind the unchanged 468 P1 conditions to the two qualified Windows nodes.

Generation acquires no primary claim and authorizes no model execution.
A later central dispatcher must attach a real permanent claim, disk ticket
and live owned-group admission to each published binding.
"""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import io
import json
import math
from pathlib import Path
import re

ROOT='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77'
SCOPE='windows_node_p1_envelope_v1'
DIRECTORY='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P1/node-envelope-v1/'
NODES={'n08':'MINIPC','n14':'RYZEN7-5825U'}
GIB=1024**3;MIB=1024**2
LIMITS=dict(native_memory_bytes=GIB,worker_memory_bytes=1280*MIB,coordinator_memory_bytes=512*MIB,
    aggregate_memory_bytes=13*GIB,minimum_free_memory_bytes=2*GIB,native_wall_seconds=1800,
    worker_wall_seconds=2400,barrier_wall_seconds=300,maximum_processes=8,maximum_workers=10,
    maximum_primary_bytes=128*MIB,maximum_log_bytes=8*MIB,reserved_primary_bytes=1152*MIB,
    group_metadata_bytes=128*MIB,minimum_local_free_bytes=32*GIB,minimum_archive_free_bytes=64*GIB)


def need(value,reason):
    if not value: raise ValueError('node_conduction_'+reason)


def encoded(value): return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def read(path): return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def batches(ids):
    need(len(ids)==len(set(ids))==468 and all(type(i) is str and re.fullmatch('[a-z0-9_]+',i) for i in ids),'full_inventory')
    ids=sorted(ids)
    return [dict(id='p1-node-b'+str(i//10).zfill(3),node='n08' if i//10%2==0 else 'n14',
                 condition_ids=ids[i:i+10]) for i in range(0,len(ids),10)]


def qualified_node(value,tag):
    need(tag in NODES and value.get('kind')=='axone_windows_node_group_control_analysis' and
        type(value.get('schema_version')) is int and value['schema_version']==1 and value.get('execution_node')==tag and
        value.get('compiled_root_commit')==ROOT and value.get('analysis_complete') is True and
        value.get('parallel_workers')==10 and value.get('parallel_windows')==90 and
        value.get('serial_windows')==9 and value.get('total_qualification_windows')==99 and
        value.get('samples_per_window')==30001 and
        type(value.get('common_native_overlap_seconds')) in (int,float) and
        math.isfinite(value['common_native_overlap_seconds']) and value['common_native_overlap_seconds']>0 and
        value.get('all_native_and_outer_jobs_closed') is True and value.get('temporary_archive_drive_released') is True,
        'qualified_node_required')


def prepare(source,data,output,producer_root,seal):
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner import conduction_runtime as runtime
    from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as claims
    e=runtime.e;h=runtime.h
    need(type(producer_root) is str and re.fullmatch('[0-9a-f]{40}',producer_root),'exact_producer')
    source=Path(source).resolve(strict=True);data,marker,_=seal.root_identity(data,h.ARCHIVE)
    closure=source_closure(source);need(closure['root']['head']==ROOT,'frozen_compiled_source')
    metadata=data/'Seals/p1-envelope-admission-5c2f63ac-01/pointer.archive.json'
    admitted,trees=runtime.admission(source,ROOT,data,metadata,seal)
    def reference(path): return dict(archive_relative=path.relative_to(data).as_posix(),**record(path))
    qualifications={};parents={}
    for tag,number in (('n08',1),('n14',2)):
        pointer=data/'Seals'/f'node-group-2afbe214-{tag}-01-analysis-{number:02}'/'pointer.archive.json'
        value=h.verified_pointer(data,pointer,seal,False);folder=h.member(data,value['attempt_relative'])
        report=read(folder/'result.json');qualified_node(report,tag)
        group_pointer=Path(report['group_pointer']).resolve(strict=True)
        need(group_pointer.is_relative_to(data/'Seals'),'group_pointer_outside_archive')
        with contextlib.redirect_stdout(io.StringIO()):
            seal.verify(argparse.Namespace(data_root=data,archive_id=h.ARCHIVE,verify_pointer=group_pointer,
                maximum_bytes=64*GIB,maximum_files=1000000))
        group=read(group_pointer)
        # This is the closed execution package, not its independent analysis.
        # The separate sealed report above must have analysis_complete=true.
        need(group['status']['role']=='analysis' and group['status']['analysis_complete'] is False,
            'execution_package_role_changed')
        execution=read(h.member(data,group['attempt_relative'])/'result.json')
        need(execution['kind']=='axone_windows_node_group_control_execution' and execution['execution_node']==NODES[tag] and
            execution['compiled_root_commit']==ROOT and execution['execution_profile']=='windows_node_parallel_m4_v1' and
            execution['complete'] is True and execution['all_owned_worker_jobs_closed'] is True and
            execution['archive_drive']['released'] is True and len(execution['cases'])==10 and
            all(v['native_checks_passed'] is True for v in execution['cases'].values()),'closed_qualification_group')
        qualifications[tag]=report
        parents[tag]=dict(analysis_pointer=reference(pointer),analysis_manifest_sha256=value['manifest']['sha256'],
            analysis_result=reference(folder/'result.json'),execution_pointer=reference(group_pointer),
            execution_manifest_sha256=group['manifest']['sha256'],qualified_windows=99,
            execution_profile='windows_node_parallel_m4_v1',new_execution_profile=SCOPE)
    manifest=read(source/(e.DIRECTORY+'manifest.json'));refs=manifest['condition_records']
    originals={r['id']:r for r in e.cases(source)}
    need(len(originals)==len(refs)==468,'original_conditions')
    cpp=e.source_record(source,'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp')['canonical_lf_sha256']
    output=Path(output);need(not output.exists(),'fresh_output');output.mkdir(parents=True)
    files={};index={};by_id={}
    def put(name,value):
        raw=encoded(value);need(name not in files and len(raw)<=1024**2,'file_budget')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        files[name]=dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
        return files[name]
    for ref in refs:
        name=ref['workspace_path'];original=read(source/name)
        need(e.source_record(source,name)==ref and originals.pop(original['id'])==original,'original_condition_changed')
        by_id[original['id']]=(original,ref)
    need(not originals,'missing_original_condition')
    groups=batches(list(by_id))
    for group in groups:
        tag=group['node'];rows=[]
        for selected in group['condition_ids']:
            original,ref=by_id[selected];key,identity=claims.identity(original,trees,cpp)
            binding=dict(kind='axone_node_conduction_condition_binding',schema_version=1,
                execution_profile=SCOPE,binding_producer_root=producer_root,compiled_root_commit=ROOT,
                execution_node=NODES[tag],node_tag=tag,group_id=group['id'],condition_id=selected,
                selected_test_id=e.PREFIX+selected,source_condition_record=ref,source_condition=original,
                primary_identity_key=key,primary_identity=identity,primary_claim_acquired=False,
                permanent_claim_directory=r'C:\Projects\nmsdk-axone-control\conduction-envelope-primary-claims-v1',
                metadata_admission=reference(metadata),node_qualification=parents[tag],
                execution_limits=LIMITS,models_executed=False,learning_allowed=False,classification_evaluated=False,
                runtime_execution_allowed=False,
                required_before_model_execution=['central_permanent_primary_claim','central_disk_reservation',
                    'published_dispatch_attachment','actual_node_capacity_samples','live_owned_group_ticket',
                    'frozen_source_and_runtime_recheck'],
                historical_bound_execution_fields_replaced=True,scientific_condition_unchanged=True)
            item=put(DIRECTORY+'cases/'+selected+'.json',binding);index[selected]=item;rows.append(item)
        group['configuration_records']=rows;group['execution_node']=NODES[tag];group['execution_limits']=LIMITS
        group['runtime_execution_allowed']=False;group['models_executed']=False
        group['kind']='axone_node_conduction_group_binding';group['schema_version']=1
        group['compiled_root_commit']=ROOT;group['binding_producer_root']=producer_root
        put(DIRECTORY+'groups/'+group['id']+'.json',group)
    put(DIRECTORY+'index.json',dict(kind='axone_node_conduction_binding_index',schema_version=1,
        compiled_root_commit=ROOT,binding_producer_root=producer_root,execution_profile=SCOPE,
        condition_count=468,group_count=47,configurations=index,
        groups=[files[DIRECTORY+'groups/'+g['id']+'.json'] for g in groups],
        group_sizes=[len(g['condition_ids']) for g in groups],primary_claims_acquired=0,
        models_executed=False,runtime_execution_allowed=False,
        metadata_admission=reference(metadata),node_qualifications=parents,
        cold_repeats_are_independent_random_trials=False))
    need(source_closure(source)==closure,'source_changed_after_preparation')
    return dict(files=files,conditions=468,groups=47,metadata_reused=True,
        node_tags=list(parents),models_executed=False,primary_claims_acquired=0,runtime_execution_allowed=False)
