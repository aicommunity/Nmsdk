"""Wait for the real541 owner; dispatch exact551 once with its full budget.

This contained controller may register/start the one authorized scientific
task551. It executes no Native body itself. A permanent dispatch claim is
written before the registrar; ambiguous registration never authorizes retry.
"""
import copy
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
import uuid

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer552-source-01'
spec=importlib.util.spec_from_file_location('P8_peer552_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
spec=importlib.util.spec_from_file_location('P8_peer552_transport',OWN/'p8_peer_closed_transport.py')
transport=importlib.util.module_from_spec(spec);sys.modules[spec.name]=transport;spec.loader.exec_module(transport)
PeerControl,load=support.PeerControl,support.load
need,read,record,ref,save,natural=(getattr(transport,n) for n in ('need','read','record','ref','save','natural'))
MIB,GIB=support.MIB,support.GIB
PARENT=C/'p8-peer551-source-01'
SOURCE551='07086b5315c278d3fcee551fc2cccd35be76314d'
BIN551='d6749de1bb6b0e727fcfde787be12c08eb402c2f'
TASK='AX551-P8-Span100-Peer-TrainCal-n14-01'
ENTRY='run-span100-peer-traincal551.py'
POLICY=dict(kind='axone_P8_peer552_deferred_first_span100_dispatch',schema_version=1,node='RYZEN7-5825U',
    target_source_root=SOURCE551,target_source_bin=BIN551,target_task=TASK,target_entry=ENTRY,
    target_descriptor=dict(bytes=2852,sha256='8c39471f23f03b2b58c5be350a8e7120ecb53fde8e1d5ce204652f3999e5c7a9'),
    target_case='p8s_span100_r01_same_o7_uniform_managed_seq',
    target_physical_sha256='870f37cde1839b812905fd3590a657d36edccb53cdb5d8e6a2a1d3efecf6725c',
    expected_predecessor=dict(pid=19784,creation_filetime='134414188900277007',job='Local\\AxoneWorker-f34baf29-6b8e-46fb-813b-69572e2d2bc8'),
    predecessor_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
    maximum_wait_seconds=118800,actual_owner_helper_checks=4,scientific_task_dispatch_allowed=True,
    Native_body_executed_by_this_worker=False,compiler_allowed=False,old_model_replay_allowed=False,
    automatic_registration_retry_allowed=False,full_P8_accepted=False,
    central_publication_relative='Reviews/p8-span100-dispatch552-01',
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=122400))
ctx=PeerControl(552,Path(__file__),POLICY,source_files=6)


def parent_source():
    need(record(PARENT/'source.json')==POLICY['target_descriptor'],'exact_original551_descriptor')
    source=read(PARENT/'source.json');need(source['kind']=='axone_P8_peer551_source' and source['root_commit']==SOURCE551 and
        source['bin_commit']==BIN551 and len(source['files'])==6,'exact_original551_source_pair')
    packs=source['packs'];need(len(packs)==2 and [v['name'] for v in packs]==['root.pack','Bin.pack'] and
        [v['repository_path'] for v in packs]==['','Bin'],'finite_original551_packs')
    receiver=ctx.out/'evidence551-receiver'
    for row in packs:
        path=PARENT/row['name'];need(0<row['bytes']<=MIB and record(path)=={k:row[k] for k in ('bytes','sha256')},'exact551_pack_bytes')
        target=receiver/row['repository_path'];target.mkdir(parents=True,exist_ok=False)
        ctx.command('init','--bare','--quiet',str(target))
        with path.open('rb') as stream:ctx.command('-C',str(target),'index-pack','--stdin',stdin=stream)
    for row in source['files']:
        path=PARENT/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==ctx.blob(receiver,SOURCE551,row['workspace_path']),'every_original551_Git_source')
    need(ctx.command('-C',str(receiver),'rev-parse',SOURCE551+':Bin').decode().strip()==BIN551 and
        (PARENT/'protocol.json').read_bytes()==ctx.blob(receiver/'Bin',BIN551,source['policy_workspace_path']) and
        record(C/ENTRY)=={k:source['entry_record'][k] for k in ('bytes','sha256')},'actual_551_protocol_gitlink_and_C_entry')
    need((OWN/'p8_private_claim_ownership.py').read_bytes()==ctx.blob(receiver,SOURCE551,
        'Scripts/StructTrain/AxoneTimeLearner/p8_private_claim_ownership.py'),'same_owner_helper_qualified_for_future551')
    parent=load('P8_peer552_actual551',PARENT/ENTRY);parent.ctx.out=ctx.out/'parent-source-reading';parent.ctx.out.mkdir(exist_ok=False)
    parent.ctx.receiver=receiver;declared,_=parent.ctx.declaration();need(declared==source,'original551_context_rechecked')
    save(ctx.out/'original551-source-check.json',dict(complete=True,source_root=SOURCE551,source_bin=BIN551,
        descriptor=ref(PARENT/'source.json'),actual_User_created_receiver=str(receiver),frozen_SDK_or_target_receivers_modified=False))
    return parent,source


def owner_checks():
    helper=load('P8_peer552_owner_helper',OWN/'p8_private_claim_ownership.py')
    positive=helper.current_owner(ctx.job,Path(__file__),POLICY['limits']);faults=[]
    identity=read(ctx.job/'owned-process.json');request=read(ctx.job/'request.json')
    for label in ('pid','creation','unrelated_actual_Job'):
        target=ctx.out/('owner-fault-'+label);target.mkdir(exist_ok=False);other_identity=copy.deepcopy(identity);other_request=copy.deepcopy(request)
        empty_job=None;api=None
        if label=='pid':other_identity['pid']+=1
        elif label=='creation':other_identity['creation_filetime']=str(int(identity['creation_filetime'])+1)
        else:
            from Scripts.StructTrain.TimeLearner.windows_process import _Windows
            api=_Windows();name='Local\\AxoneWorker-'+str(uuid.uuid4());empty_job=api.create_job(None,name);api.check(empty_job)
            other_identity['job_name']=other_request['job_name']=name
        save(target/'owned-process.json',other_identity);save(target/'request.json',other_request)
        try:
            try:helper.current_owner(target,Path(__file__),POLICY['limits'])
            except ValueError as error:faults.append(dict(field=label,rejected=True,reason=str(error)))
            else:raise ValueError('P8_peer552_invalid_owner_accepted_'+label)
        finally:
            if empty_job is not None:api.close(empty_job)
    need(len(faults)+1==POLICY['actual_owner_helper_checks'],'four_actual_current_owner_checks')
    save(ctx.out/'current-owner-helper-checks.json',dict(complete=True,positive=positive,negative_controls=faults,
        actual_checks=4,Native_executed=False,scientific_task_started=False))


def ensure_absent_task(label):
    # This read is before the permanent dispatch claim. Registrar independently
    # rejects an existing wrapper/task again immediately before registration.
    code="$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';@{wrapper_exists=(Test-Path -LiteralPath 'C:\\Projects\\nmsdk-axone-control\\"+TASK+".ps1');task_exists=($null -ne (Get-ScheduledTask -TaskName '"+TASK+"' -ErrorAction SilentlyContinue))}|ConvertTo-Json -Compress"
    done=subprocess.run([r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe','-NoProfile','-NonInteractive','-Command',code],
        capture_output=True,timeout=60,creationflags=0x08000000)
    need(len(done.stdout)+len(done.stderr)<=65536 and done.returncode==0,'actual_small_scheduler_query')
    value=json.loads(done.stdout.decode('utf-8-sig'));need(value==dict(wrapper_exists=False,task_exists=False),'target551_has_never_been_registered')
    save(ctx.out/(label+'-scheduler.json'),value)


def worker():
    state=dict(complete=False,finished=False,Native_body_executed_by_this_worker=False,compiler_executed=False,
        scientific_task_started=False,dispatch_claim_consumed=False,automatic_registration_retry_allowed=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();parent,source=parent_source();owner_checks()
        root=parent.shared_root();parent.basis(root,source,claim_absent=True);ensure_absent_task('before-wait')
        previous=C/'p8-peer541-ryzen7-5825u-01'
        waiting=transport.wait_owner(previous,p['expected_predecessor'],p['maximum_wait_seconds']);save(ctx.out/'actual-predecessor-wait.json',waiting)
        closed=transport.closed_actor(previous/'owned-job',p['expected_predecessor'],p['predecessor_limits'])
        need(closed['result']==read(previous/'owner.json'),'same_original_whole541_closure')
        parent.closed_predecessor();parent.basis(root,source,claim_absent=True);ensure_absent_task('before-dispatch')
        claim=root/'DispatchClaims/P8PrivateTrainCal'/p['target_physical_sha256']/'first-owner-dispatch.json'
        claim.parent.mkdir(parents=True,exist_ok=False);state['dispatch_claim_directory_created']=True
        declaration=dict(kind='axone_P8_deferred_private_TrainCal_owner_dispatch',schema_version=1,
            target_source_root=SOURCE551,target_source_bin=BIN551,target_task=TASK,target_case=p['target_case'],
            target_physical_execution_sha256=p['target_physical_sha256'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            actual_closed_predecessor=ref(previous/'owner.json'),actual_closed_predecessor_identity=closed['identity'],
            target_descriptor=ref(PARENT/'source.json'),actual_trigger_owner=read(ctx.job/'owned-process.json'),
            automatic_registration_retry_allowed=False,scientific_case_complete=False,full_P8_accepted=False)
        save(claim,declaration);state.update(dispatch_claim_consumed=True,dispatch_claim=ref(claim))
        stdout,stderr=ctx.out/'register551.stdout.log',ctx.out/'register551.stderr.log'
        with stdout.open('xb') as out,stderr.open('xb') as err:
            done=subprocess.run([r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass',
                '-File',str(PARENT/'Register-AxoneOwnedPipeline.ps1'),'-SourceDirectory',str(PARENT),'-Entry',ENTRY,'-TaskName',TASK],
                stdout=out,stderr=err,timeout=120,creationflags=0x08000000)
        need(stdout.stat().st_size<=65536 and stderr.stat().st_size<=65536 and done.returncode==0,'single_actual551_registration_no_automatic_retry')
        registered=json.loads(stdout.read_text(encoding='utf-8-sig'))
        need(registered['task']==TASK and registered['producer_root']==SOURCE551 and registered['models_executed_by_registrar'] is False,
            'exact551_registered_and_start_requested')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],scientific_task_started=True,
            exact551_registration=registered,scientific_case_complete=False,scientific_result_attested=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


def publish_closed_controller():
    value=read(ctx.out/'verification.json');need(value['complete'] is True and natural(read(ctx.out/'owner.json')),'closed552_dispatch_controller')
    parent=load('P8_peer552_publication_root',PARENT/ENTRY);parent.ctx.out=ctx.out
    root=parent.shared_root();target=root/POLICY['central_publication_relative'];target.mkdir(parents=True,exist_ok=False)
    rows,total=transport.inventory(ctx.out,16*MIB,1000)
    for name,value in rows.items():transport.copy_new(ctx.out/name,target/name,value)
    source=read(OWN/'source.json');context=target/'execution-context';context.mkdir(exist_ok=False)
    for name in [r['name'] for r in source['files']]+['source.json','protocol.json','source-packet-verification.json']:
        transport.copy_new(OWN/name,context/name,record(OWN/name))
    save(target/'closed-publication.json',dict(complete=True,producer_root=source['root_commit'],producer_bin=source['bin_commit'],
        files=rows,total_bytes=total,actual_closed_controller=read(ctx.out/'owner.json'),
        exact_scientific551_task_start_requested=True,scientific551_case_complete=False,full_P8_accepted=False))


def main():
    if sys.argv[1:]==['--worker']:return worker()
    result=ctx.run()
    if result==0:publish_closed_controller()
    return result


if __name__=='__main__':raise SystemExit(main())
