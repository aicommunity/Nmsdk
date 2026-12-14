"""Issue permanent P1 claims and exact peer attachments on .15, without Calculate."""
from __future__ import annotations
import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import unittest
import uuid

SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CTL=Path(r'C:\Projects\nmsdk-axone-control')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
BIN='b49ea5e22126b58e26adb9ac4cf338b60ad205c3'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True)
    p.add_argument('--groups',nargs='+',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('node_p1_dispatch_server15')
    sys.dont_write_bytecode=True;own=Path(__file__).parent
    sys.path[:0]=[str(own),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    import node_conduction_execution as x
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as claims
    from Scripts.StructTrain.AxoneTimeLearner import conduction_operating_envelope as envelope
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.run_main_matrix_case import exclusive_dispatch
    def published(repo,commit,name):return subprocess.check_output([str(GIT),'-C',str(repo),'show',commit+':'+name],creationflags=0x08000000)
    spec=importlib.util.spec_from_file_location('node_p1_dispatch_seal',own/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    data,marker,_=seal.root_identity(DATA,x.ARCHIVE)
    out=a.output.resolve();x.need(not out.exists() and out.is_relative_to(CTL),'node_p1_dispatch_fresh_output');out.mkdir()
    x.need(len(a.groups)==len(set(a.groups)) and 1<=len(a.groups)<=2,'node_p1_dispatch_at_most_one_group_per_node')
    index_name=x.binding.DIRECTORY.removeprefix('Bin/')+'index.json'
    index=json.loads(published(CACHE/'Bin',BIN,index_name));ids=list(index['configurations'])
    x.need(index['condition_count']==468 and index['group_count']==47 and index['runtime_execution_allowed'] is False,
        'node_p1_published_binding_index')
    producer_records=[]
    for name in x.PRODUCERS:
        raw=(own/name).read_bytes().replace(b'\r\n',b'\n')
        x.need(raw==published(CACHE,a.producer_root,x.SCRIPTS+name),'node_p1_producer_not_published:'+name)
        producer_records.append(dict(workspace_path=x.SCRIPTS+name,canonical_lf_bytes=len(raw),
            canonical_lf_sha256=__import__('hashlib').sha256(raw).hexdigest()))
    closure=source_closure(SDK);x.need(closure['root']['head']==x.ROOT,'node_p1_dispatch_frozen_source')
    metadata=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json')
    inherited=x.read(metadata);x.need(closure==inherited['compiled_source_closure'],'node_p1_metadata_compiled_source')
    groups={};nodes=set()
    for name in a.groups:
        raw=published(CACHE/'Bin',BIN,x.binding.DIRECTORY.removeprefix('Bin/')+'groups/'+name+'.json')
        group=json.loads(raw);x.need(group['id']==name and group['node'] not in nodes,'node_p1_unique_node_assignment')
        nodes.add(group['node']);groups[name]=group
    claims_dir=CTL/'conduction-envelope-primary-claims-v1';claims_dir.mkdir(exist_ok=True)
    pool_dir=CTL/'node-conduction-primary-capacity-v1'
    result=dict(kind='axone_node_conduction_dispatch_preparation',schema_version=1,producer_root=a.producer_root,
        binding_bin_commit=BIN,complete=False,models_executed=False,new_cpp_metadata_executions=0,groups=[])
    with exclusive_dispatch(CTL/'conduction-dispatch-worker.lock'):
        pool=DiskCapacity(pool_dir) if pool_dir.exists() else DiskCapacity.create(pool_dir,data,x.ARCHIVE,marker['volume_serial'],1024*x.binding.GIB)
        x.need(pool.capability['storage_id']==x.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
            Path(pool.capability['disk_root'])==data,'node_p1_central_pool_identity')
        for name,declared in groups.items():
            destination=data/'Dispatch/P1/node-envelope-v1'/name
            x.need(not destination.exists(),'node_p1_dispatch_already_prepared_no_retry')
            destination.mkdir(parents=True);(destination/'bindings').mkdir();(destination/'claims').mkdir();(destination/'receipts').mkdir()
            requests=[];captured={};case_configs={}
            for case in declared['condition_ids']:
                attempt=x.attempt(case,ids);ref=index['configurations'][case]
                raw=published(CACHE/'Bin',BIN,ref['workspace_path'].removeprefix('Bin/'));config=json.loads(raw)
                x.need(len(raw)==ref['canonical_lf_bytes'] and __import__('hashlib').sha256(raw).hexdigest()==ref['canonical_lf_sha256'],
                    'node_p1_published_case_changed')
                original=config['source_condition'];source_ref=config['source_condition_record']
                x.need(envelope.source_record(SDK,source_ref['workspace_path'])==source_ref and
                    x.read(SDK/source_ref['workspace_path'])==original,'node_p1_actual_original_condition_changed')
                primary=config['primary_identity'];key,value=claims.identity(original,primary['production_library_trees'],primary['producer_cpp_sha256'])
                x.need(key==config['primary_identity_key'] and value==primary and not (claims_dir/key).exists(),
                    'node_p1_existing_primary_no_retry')
                for path in (data/'NativeChecks'/attempt,data/'Seals'/attempt):x.need(not path.exists(),'node_p1_existing_output_no_retry')
                captured[case]=(attempt,config,raw)
                requests.append(dict(attempt_id=attempt,case_id=case,root_commit=x.ROOT,
                    amount=x.LIMITS['reserved_primary_bytes'],owner_nonce=str(uuid.uuid4()),purpose='native'))
            meta_id='p1-node-2afbe214-'+name+'-01'
            requests.append(dict(attempt_id=meta_id,case_id='p1_node_group_metadata',root_commit=x.ROOT,
                amount=x.LIMITS['group_metadata_bytes'],owner_nonce=str(uuid.uuid4()),purpose='analysis'))
            x.need(shutil.disk_usage(data).free>=x.LIMITS['minimum_archive_free_bytes']+sum(r['amount'] for r in requests),
                'node_p1_dispatch_disk_preflight')
            tickets=pool.reserve_many(requests)
            def reference(path):return dict(archive_relative=path.relative_to(data).as_posix(),**x.record(path))
            group=dict(kind='axone_node_conduction_dispatch',schema_version=1,id=name,compiled_root_commit=x.ROOT,
                producer_root_commit=a.producer_root,binding_bin_commit=BIN,execution_profile=x.SCOPE,
                execution_node=declared['execution_node'],node_tag=declared['node'],execution_limits=x.LIMITS,
                binding_group=declared,producer_records=producer_records,metadata_contract_record=x.record(metadata),
                runtime_execution_allowed=True,metadata_ticket=reference(tickets[meta_id]),slots=[])
            for case,(attempt,config,raw) in captured.items():
                primary=config['primary_identity'];claim=claims.acquire(claims_dir,config['source_condition'],
                    primary['production_library_trees'],primary['producer_cpp_sha256'],x.ROOT,attempt)
                config_path=destination/'bindings'/(case+'.json');config_path.write_bytes(raw)
                claim_copy=destination/'claims'/(attempt+'.json');shutil.copy2(claim,claim_copy)
                x.need(x.record(claim)==x.record(claim_copy),'node_p1_claim_capture_changed')
                body=dict(kind='axone_node_conduction_scientific_binding',schema_version=1,producer_root_commit=a.producer_root,
                    group_id=name,case_id=case,attempt_id=attempt,configuration=reference(config_path),
                    primary_claim_snapshot=reference(claim_copy),central_claim_authority=dict(path=str(claim),record=x.record(claim)),
                    capacity_ticket=reference(tickets[attempt]))
                path=destination/(attempt+'-binding.json');x.write(path,body)
                row=dict(case_id=case,attempt_id=attempt,scientific_binding=reference(path),
                    start_receipt_relative=(destination/'receipts'/(attempt+'.started.json')).relative_to(data).as_posix())
                group['slots'].append(row);case_configs[case]=path
            x.validate_group_schema(group)
            for row in group['slots']:x.scientific_binding(data,case_configs[row['case_id']],group=group,
                case_id=row['case_id'],attempt_id=row['attempt_id'])
            # Mutate real attachments in a separate review directory; all must refuse.
            tests_dir=out/(name+'-negative-binding-tests');tests_dir.mkdir();checks=0
            row=group['slots'][0];original=x.read(case_configs[row['case_id']])
            for field,bad in (('case_id','wrong_case'),('attempt_id','wrong-attempt'),('group_id','wrong-group'),
                ('producer_root_commit','0'*40),('configuration',dict(original['configuration'],sha256='0'*64)),
                ('primary_claim_snapshot',dict(original['primary_claim_snapshot'],sha256='0'*64)),
                ('capacity_ticket',dict(original['capacity_ticket'],sha256='0'*64))):
                value=copy.deepcopy(original);value[field]=bad;path=tests_dir/(str(checks)+'.json');x.write(path,value)
                try:x.scientific_binding(data,path,group=group,case_id=row['case_id'],attempt_id=row['attempt_id'])
                except (RuntimeError,ValueError,KeyError):checks+=1
                else:raise RuntimeError('node_p1_changed_binding_was_admitted:'+field)
            x.need(checks==7,'node_p1_negative_binding_inventory')
            x.write(destination/'group.json',group)
            result['groups'].append(dict(id=name,execution_node=group['execution_node'],dispatch=reference(destination/'group.json'),
                primary_claims_acquired=len(group['slots']),negative_binding_checks_passed=checks,models_executed=False))
        with pool.transaction() as db:result['quantities']=pool.quantities(db)
    x.need(source_closure(SDK)==closure,'node_p1_dispatch_sdk_changed');result['complete']=True
    x.write(out/'result.json',result);print(json.dumps(result));return 0


if __name__=='__main__':raise SystemExit(main())
