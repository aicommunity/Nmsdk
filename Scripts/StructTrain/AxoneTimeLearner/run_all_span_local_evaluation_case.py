"""Execute one bound P6 local outcome with an immutable claim and disk quota."""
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
import all_span_local_evaluation as e
import main_evaluation_lineage as h
from main_capacity import DiskCapacity,record
import main_evaluation_claim as claims
from main_execution_budget import GIB,validate_limits

GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
CLAIMS=Path(r'C:\Projects\nmsdk-axone-control\all-span-local-evaluation-claims-v1')


def group_mode(ticket,reservation):
    h.need((ticket is None)==(reservation is None),'local_eval_group_requires_preallocated_capacity')
    return ticket is not None


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','runtime','cache','data-root'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    p.add_argument('--native-group-ticket',type=Path);p.add_argument('--capacity-reservation',type=Path)
    a=p.parse_args();sys.dont_write_bytecode=True
    grouped=group_mode(a.native_group_ticket,a.capacity_reservation)
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'local_eval_dispatch_server_and_source')
    source=a.source_root.resolve(strict=True);runtime=a.runtime.resolve(strict=True);cache=a.cache.resolve(strict=True)
    environment=dict(os.environ);environment['PATH']=str(Path(GIT).parent)+os.pathsep+environment.get('PATH','')
    environment.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    head=subprocess.check_output([GIT,'-C',str(source),'rev-parse','HEAD'],env=environment).decode().strip()
    h.need(head==a.root_commit,'local_eval_dispatch_exact_source')
    index=h.read(source/(e.RUNTIME+'conditions.json'))
    h.need(index['runtime_execution_allowed'] is True and index['protocol_id']==e.PROTOCOL and
           a.condition_id in index['bound_condition_ids'],'local_eval_dispatch_bound_index_required')
    config_record=index['configurations'][a.condition_id]
    h.need(e.source_record(source,config_record['workspace_path'])==config_record,'local_eval_dispatch_configuration_changed')
    config=h.read(source/config_record['workspace_path'])
    checked=e.runtime_configuration(source,config);limits=config['execution_limits'];validate_limits(limits)
    inputs=checked['inputs'];seal=h.load('local_eval_dispatch_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'))
    data,marker,_=seal.root_identity(a.data_root,h.ARCHIVE)
    h.need(config['archive_id']==h.ARCHIVE and Path(config['data_root']).resolve(strict=True)==data,'local_eval_dispatch_data_root')
    parent=e.parent(data,h.member(data,inputs['native_pointer_relative']),h.member(data,inputs['analysis_pointer_relative']),
                    h.member(data,inputs['cold_analysis_pointer']['archive_relative']),seal)
    codec=h.load('local_eval_dispatch_codec',source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    actual=e.training_entry(data,parent,a.condition_id,codec);matches=[r for r in inputs['cases'] if r['id']==a.condition_id]
    h.need(len(matches)==1 and matches[0]==actual['entry'] and config['span_ms']==parent['span'] and
           config['training_condition_sha256']==h.sha(actual['condition_raw']),'local_eval_dispatch_parent_changed')
    e.bound_admission(source,source,a.root_commit,data,config['declaration_admission'],seal)
    h.need(e.pointer_record(data,parent['cold_path'],parent['cold_pointer'])==inputs['cold_analysis_pointer'],
           'local_eval_dispatch_bound_cold_pointer_changed')
    protocol=h.read(source/(h.BASE+'protocols/'+e.PROTOCOL+'.json'))
    h.need(protocol['kind']=='axone_all_spans_local_m4_evaluation_contract' and protocol['runtime_execution_allowed'] is True and
        protocol['one_guarded_condition_per_process_required'] is True and protocol['maximum_evaluation_windows']==317 and
        a.condition_id in protocol['bound_condition_ids'] and config_record in protocol['source_records'],'local_eval_dispatch_protocol_scope')
    ordinal=sorted(index['configurations']).index(a.condition_id);attempt_id=f'alme-{a.root_commit[:8]}-{ordinal:03d}-01'
    attempt=data/'NativeChecks'/attempt_id;control=data/'Experiments'/('dispatch-'+attempt_id)
    h.need(not attempt.exists() and not control.exists() and not (data/'Seals'/attempt_id).exists(),'local_eval_dispatch_no_retry')
    h.need(Path(config['dispatch_claim_directory'])==CLAIMS,'local_eval_dispatch_claim_registry_changed');CLAIMS.mkdir(exist_ok=True)
    claim_binding={'case_id':a.condition_id,'native_pointer':{'manifest_sha256':parent['native']['pointer']['manifest']['sha256']},
                   'archive':{'raw_sha256':actual['entry']['archive']['raw_sha256']}}
    claim=(claims.existing if grouped else claims.acquire)(CLAIMS,a.condition_id,claim_binding,a.root_commit,attempt_id,protocol_id=e.PROTOCOL)
    control.mkdir(parents=True)
    state={'kind':'axone_all_span_local_evaluation_dispatch','schema_version':1,'condition_id':a.condition_id,'span_ms':config['span_ms'],
        'root_commit':a.root_commit,'attempt_id':attempt_id,'primary_claim':{'path':str(claim),**record(claim)},
        'native_controller_started':False,'native_process_closure_verified':False,'independent_evaluation_audit_complete':False,
        'scientific_result':None,'complete':False,'finished':False}
    try:
        h.need(shutil.disk_usage(data).free>=limits['minimum_free_bytes']+limits['maximum_primary_bytes']+GIB,'local_eval_dispatch_free_disk')
        pool=DiskCapacity(config['capacity_policy']['registry_directory'])
        h.need(record(pool.directory/'capability.json')==config['capacity_policy']['capability_record'] and
            pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
            Path(pool.capability['disk_root']).resolve(strict=True)==data,'local_eval_dispatch_capacity_changed')
        if grouped:
            ticket_path=a.capacity_reservation.resolve(strict=True)
            admitted=pool.admit(ticket_path,case_id=a.condition_id,root_commit=a.root_commit,storage_id=h.ARCHIVE,
                minimum_bytes=limits['maximum_primary_bytes']+GIB)
            h.need(admitted['ticket']['attempt_id']==attempt_id,'local_eval_preallocated_attempt_disagrees')
        else:ticket_path=pool.reserve(attempt_id,a.condition_id,a.root_commit,limits['maximum_primary_bytes']+GIB,str(uuid.uuid4()))
        ticket=h.read(ticket_path);state['disk_reservation']={'path':str(ticket_path),**record(ticket_path)}
        arguments=[sys.executable,'-I','-S','-B',str(source/(h.SCRIPTS+'Run-Server15NativeGate.py')),
            '--source-root',str(source),'--runtime',str(runtime),'--cache',str(cache),
            '--protocol',str(source/(h.BASE+'protocols/'+e.PROTOCOL+'.json')),'--data-root',str(data),'--output',str(attempt),
            '--archive-id',h.ARCHIVE,'--expected-root-commit',a.root_commit,'--partition','all','--case-id',e.TEST_PREFIX+a.condition_id,
            '--wall-seconds',str(limits['maximum_wall_seconds']),'--memory-bytes',str(limits['maximum_memory_bytes']),
            '--main-condition',str(source/config_record['workspace_path']),'--capacity-reservation',str(ticket_path)]
        if grouped:
            path=a.native_group_ticket.resolve(strict=True);arguments+=['--native-group-ticket',str(path)]
            state['native_group_ticket']={'path':str(path),**record(path)}
        (control/'request.json').write_bytes(e.encoded({'arguments':arguments,'limits':limits}));state['native_controller_started']=True
        (control/'state.json').write_bytes(e.encoded(state))
        with (control/'supervisor.stdout.log').open('xb') as stdout,(control/'supervisor.stderr.log').open('xb') as stderr:
            child=subprocess.run(arguments,stdout=stdout,stderr=stderr,env=environment,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        state['supervisor_returncode']=child.returncode
        h.need((attempt/'result.json').exists(),'local_eval_dispatch_missing_terminal_reservation_retained')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=data,archive_id=h.ARCHIVE,attempt=attempt,role='native',seal_id=attempt_id,maximum_bytes=64*GIB,maximum_files=1000000))
            pointer_path=data/'Seals'/attempt_id/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=data,archive_id=h.ARCHIVE,verify_pointer=pointer_path,maximum_bytes=64*GIB,maximum_files=1000000))
        pointer=h.read(pointer_path);closed=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        state.update(native_process_closure_verified=True,native_pointer={'path':str(pointer_path),**record(pointer_path)},quantity_commit=closed,
            native_checks_passed=pointer['status']['native_checks_passed'],complete=True,
            status='native_passed_pending_independent_evaluation_audit' if pointer['status']['native_checks_passed'] else 'closed_native_failure')
    except Exception:state.update(status='stopped_without_retry',failure=traceback.format_exc())
    state['finished']=True;(control/'state.json').write_bytes(e.encoded(state))
    print(json.dumps({k:state.get(k) for k in ('condition_id','status','complete','native_checks_passed','failure')}))
    return 0 if state.get('native_checks_passed') is True and state['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
