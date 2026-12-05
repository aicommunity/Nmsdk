"""Dispatch one real audited main Train outcome to guarded P6, without retry."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h
import bind_main_axone_evaluation as binder
import generate_main_axone_evaluation_source as generator
from main_capacity import DiskCapacity,record
from main_evaluation_claim import acquire,existing
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_first_execution as first_execution
from main_execution_budget import GIB,validate_limits

GIT=binder.GIT
CLAIMS=Path(r'C:\Projects\nmsdk-axone-control\main-evaluation-claims-v1')

def document(source,record0):
    raw=h.member(source,record0['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
    h.need(len(raw)==record0['canonical_lf_bytes'] and h.sha(raw)==record0['canonical_lf_sha256'],
           'main_eval_dispatch_declared_document_changed')
    return json.loads(raw)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','runtime','cache','data-root'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    p.add_argument('--capacity-reservation',type=Path);p.add_argument('--native-group-ticket',type=Path)
    a=p.parse_args();sys.dont_write_bytecode=True
    grouped=a.native_group_ticket is not None
    h.need(grouped==(a.capacity_reservation is not None),'main_eval_dispatch_group_ticket_and_capacity_required_together')
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'main_eval_dispatch_server_and_source')
    source=a.source_root.resolve(strict=True);runtime=a.runtime.resolve(strict=True);cache=a.cache.resolve(strict=True)
    h.need(binder.git(source,'rev-parse','HEAD')==a.root_commit,'main_eval_dispatch_frozen_source')
    index=h.read(source/(h.BASE+'P6/main-axone-evaluation-index.json'))
    h.need(index['runtime_execution_allowed'] is True and index['protocol_id']=='P6-main-axone-evaluation-v3' and
           a.condition_id in index['bound_condition_ids'] and a.condition_id in index['configurations'],
           'main_eval_dispatch_requires_bound_case')
    config_record=index['configurations'][a.condition_id];config=document(source,config_record)
    condition=document(source,config['source_condition_record']);corpus=document(source,config['corpus_record'])
    generator.validate(config,condition,corpus);limits=config['execution_limits'];validate_limits(limits)
    if grouped:
        from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_group_admission as group
        group.condition_valid(h.read(source/binder.PROTOCOL),config,group.PREFIX+a.condition_id,
            limits['maximum_memory_bytes'],limits['maximum_wall_seconds'])
    else:h.need('group_resource_profile' not in config,'main_eval_dispatch_group_profile_requires_slot')
    seal=h.load('main_eval_dispatch_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'))
    data,marker,_=seal.root_identity(a.data_root,h.ARCHIVE)
    h.need(config['archive_id']==h.ARCHIVE and Path(config['data_root']).resolve(strict=True)==data,'main_eval_dispatch_data_root')
    binding=config['training_binding']
    actual=binder.bound_parent(source,data,a.condition_id,binding,seal)
    h.need(actual['binding']==binding and actual['parent']['case_id']==a.condition_id,'main_eval_dispatch_actual_parent_changed')
    protocol=h.read(source/(h.BASE+'protocols/P6-main-axone-evaluation-v3.json'))
    h.need(protocol['kind']=='axone_main_evaluation_contract' and protocol['runtime_execution_allowed'] is True and
           protocol['one_guarded_condition_per_process_required'] is True and protocol['maximum_evaluation_windows']==317 and
           a.condition_id in protocol['bound_condition_ids'] and
           config_record in protocol['source_records'],'main_eval_dispatch_protocol_scope')
    names=list(index['configurations']);ordinal=names.index(a.condition_id)
    attempt_id=f'ae-{a.root_commit[:8]}-{ordinal:03d}-01'
    attempt=data/'NativeChecks'/attempt_id;control=data/'Experiments'/('dispatch-'+attempt_id)
    h.need(not attempt.exists() and not control.exists() and not (data/'Seals'/attempt_id).exists(),'main_eval_dispatch_attempt_exists_no_retry')
    h.need(Path(config['dispatch_claim_directory'])==CLAIMS,'main_eval_dispatch_claim_registry_changed')
    CLAIMS.mkdir(exist_ok=True)
    claim=(first_execution.existing(SimpleNamespace(config=config,source=source,data=data,attempt=attempt_id,seal=seal),a.root_commit)
        if grouped else acquire(CLAIMS,a.condition_id,binding,a.root_commit,attempt_id))
    control.mkdir(parents=True)
    state={'kind':'axone_main_evaluation_dispatch','schema_version':1,'condition_id':a.condition_id,
           'root_commit':a.root_commit,'attempt_id':attempt_id,'primary_claim':{'path':str(claim),**record(claim)},
           'native_controller_started':False,'native_process_closure_verified':False,
           'independent_evaluation_audit_complete':False,'scientific_result':None,'complete':False,'finished':False}
    try:
        h.need(shutil.disk_usage(data).free>=limits['minimum_free_bytes']+limits['maximum_primary_bytes']+GIB,
               'main_eval_dispatch_insufficient_space')
        pool=DiskCapacity(config['capacity_policy']['registry_directory'])
        h.need(record(pool.directory/'capability.json')==config['capacity_policy']['capability_record'] and
               pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
               Path(pool.capability['disk_root']).resolve(strict=True)==data,'main_eval_dispatch_quantity_capability_changed')
        if grouped:
            ticket_path=a.capacity_reservation.resolve(strict=True)
            admitted=pool.admit(ticket_path,case_id=a.condition_id,root_commit=a.root_commit,storage_id=h.ARCHIVE,
                minimum_bytes=limits['maximum_primary_bytes']+GIB)
            h.need(admitted['ticket']['attempt_id']==attempt_id,'main_eval_dispatch_preallocated_attempt_disagrees')
        else:ticket_path=pool.reserve(attempt_id,a.condition_id,a.root_commit,limits['maximum_primary_bytes']+GIB,str(uuid.uuid4()))
        ticket=h.read(ticket_path);state['disk_reservation']={'path':str(ticket_path),**record(ticket_path)}
        environment=dict(os.environ);environment['PATH']=str(Path(GIT).parent)+os.pathsep+environment.get('PATH','')
        environment.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
                           GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
        arguments=[sys.executable,'-I','-S','-B',str(source/(h.SCRIPTS+'Run-Server15NativeGate.py')),
            '--source-root',str(source),'--runtime',str(runtime),'--cache',str(cache),
            '--protocol',str(source/(h.BASE+'protocols/P6-main-axone-evaluation-v3.json')),
            '--data-root',str(data),'--output',str(attempt),'--archive-id',h.ARCHIVE,
            '--expected-root-commit',a.root_commit,'--partition','all',
            '--case-id','P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+a.condition_id,
            '--wall-seconds',str(limits['maximum_wall_seconds']),'--memory-bytes',str(limits['maximum_memory_bytes']),
            '--main-condition',str(source/config_record['workspace_path']),'--capacity-reservation',str(ticket_path)]
        if grouped:
            path=a.native_group_ticket.resolve(strict=True);arguments+=['--native-group-ticket',str(path)]
            state['native_group_ticket']={'path':str(path),**record(path)}
        (control/'request.json').write_text(json.dumps({'arguments':arguments,'limits':limits},indent=2)+'\n',encoding='utf-8')
        state['native_controller_started']=True
        (control/'state.json').write_text(json.dumps(state,indent=2)+'\n',encoding='utf-8')
        with (control/'supervisor.stdout.log').open('xb') as stdout,(control/'supervisor.stderr.log').open('xb') as stderr:
            child=subprocess.run(arguments,stdout=stdout,stderr=stderr,env=environment,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        state['supervisor_returncode']=child.returncode
        h.need((attempt/'result.json').exists(),'main_eval_dispatch_missing_terminal_record_reservation_retained')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=data,archive_id=h.ARCHIVE,attempt=attempt,role='native',seal_id=attempt_id,
                                     maximum_bytes=64*GIB,maximum_files=1000000))
            pointer_path=data/'Seals'/attempt_id/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=data,archive_id=h.ARCHIVE,verify_pointer=pointer_path,
                                       maximum_bytes=64*GIB,maximum_files=1000000))
        pointer=h.read(pointer_path);capacity=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        state.update(native_process_closure_verified=True,native_pointer={'path':str(pointer_path),**record(pointer_path)},
                     quantity_commit=capacity,native_checks_passed=pointer['status']['native_checks_passed'],complete=True,
                     status='native_passed_pending_independent_evaluation_audit' if pointer['status']['native_checks_passed'] else 'closed_native_failure')
    except Exception:state.update(status='stopped_without_retry',failure=traceback.format_exc())
    state['finished']=True
    (control/'state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:state.get(key) for key in ('condition_id','status','complete','native_checks_passed','failure')}))
    return 0 if state.get('native_checks_passed') is True and state['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
