"""Reserve the already stopped .15 ticket issuer using its ORIGINAL file lock."""
import ctypes,hashlib,json,math,re,subprocess,time
from pathlib import Path
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.TimeLearner.windows_process import _Windows

CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SHARED=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\n15')
NODE_SOURCE=CONTROL/'peer-main-queue236-source-01'
QUEUE='174170e8c61427766897a4c3b658dc0b8ef3a3a1'
SCIENCE='2d04f864c50668c291dc60a165a0fe94d2f7835a'
COMPILED='b80d969ba8fdd93227673bb6a48047aa28b70c42'
GROUP='peer-main-b80d969b-g06-n15-01'
TASK='AX236-Queue-Node-n15-01'
MANIFEST_SHA='bf7b7998692c15e56db4b2dfe2efe50db8280ea4f01f466f8411dbf7504d55c5'
NODE_SOURCE_SHA='a8e8735e994998bf4e9b2243aacc25c8fb343889c6861af689fb71bf20c16838'
NODE_LOCK=CONTROL/'main-peer-queue-node-n15.lock'
CLAIMS=CONTROL/'main-peer-queue-executions-v1'
def need(value,why):
    if not value:raise ValueError('node_native_reservation_'+why)
def read(path):
    path=Path(path);need(path.stat().st_size<=1024**2,'metadata_size_budget')
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def normalized(path):return str(path).replace('\\','/').rstrip('/').lower()
def scheduler_snapshot():
    code=("$ErrorActionPreference='Stop';$s=New-Object -ComObject 'Schedule.Service';$s.Connect();"
          "$t=$s.GetFolder('\\').GetTask('"+TASK+"');"
          "[pscustomobject]@{name=$t.Name;state=[int]$t.State;result=[int]$t.LastTaskResult;triggers=[int]$t.Definition.Triggers.Count;"
          "instances=[int]$t.GetInstances(0).Count;actions=@($t.Definition.Actions|ForEach-Object{[pscustomobject]@{path=$_.Path;arguments=$_.Arguments}})}|ConvertTo-Json -Depth 4 -Compress")
    done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000)
    need(done.returncode==0 and len(done.stdout)<=128*1024,'actual_scheduler_snapshot')
    return json.loads(done.stdout.decode('utf-8-sig'))
def original_group_process(pid,creation):
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
    process=open_process(0x101000,False,pid)
    if not process:
        need(ctypes.get_last_error()==87,'cannot_query_original_group_process')
        return dict(original_running=False,pid_not_present=True)
    try:
        identity=api.identity(process);same=identity['creation_filetime']==creation
        return dict(original_running=same and api.running(process),pid_reused=not same,actual_identity=identity)
    finally:api.close(process)
def validate(value,now):
    owner=value['owner'];available=value['availability'];task=value['task']
    need(owner.get('kind')=='axone_peer_main_queue_node'and owner.get('execution_node')=='AQUA3060'and owner.get('queue_source_commit')==QUEUE and
         owner.get('scientific_producer_root')==SCIENCE and owner.get('compiled_root_commit')==COMPILED,'original_poller_scope')
    need(owner.get('finished')is True and owner.get('complete')is False and owner.get('models_executed_by_poller')is False and
         owner.get('phase')=='closed_group_requires_review_no_automatic_model_retry','poller_not_terminal')
    need(value['shared_owner']==owner,'shared_poller_receipt_changed')
    need(type(owner.get('groups'))is list and len(owner['groups'])==1,'unexpected_original_groups')
    group=owner['groups'][0]
    need(group.get('group_ordinal')==6 and group.get('group_name')==GROUP and group.get('finished')is True and group.get('group_exit_observed')is True and
         group.get('consolidated_closed_group')is True and group.get('returncode')==1,'original_group_not_closed')
    need(value['closed_group']==group,'closed_group_receipt_changed')
    times=group['process_times'];identity=group['process_identity']
    need(type(group.get('pid'))is int and group['pid']>0 and times['creation_filetime']==identity['creation_filetime']and
         str(times['creation_filetime']).isdigit()and str(times['exit_filetime']).isdigit()and int(times['exit_filetime'])>int(times['creation_filetime']),'original_group_exit_identity')
    need(value['process_probe'].get('original_running')is False,'original_group_process_still_live')
    aggregate=value['archive_group']
    need(aggregate.get('finished')is True and aggregate.get('complete')is False and aggregate.get('group_ordinal')==6 and aggregate.get('execution_node')=='AQUA3060'and
         aggregate.get('compiled_root_commit')==COMPILED and aggregate.get('all_owned_worker_jobs_closed')is True,'original_owned_jobs_not_closed')
    need(available==owner.get('last_availability')and available.get('kind')=='axone_peer_main_queue_node_availability'and
         available.get('execution_node')=='AQUA3060'and available.get('queue_source_commit')==QUEUE,'original_availability_changed')
    stamp=available.get('utc_unix')
    need(type(stamp)in(int,float)and math.isfinite(stamp)and type(now)in(int,float)and math.isfinite(now)and now-stamp>120,'availability_still_fresh')
    need(task.get('name')==TASK and task.get('state')in(1,3)and task.get('result')==1 and task.get('triggers')==0 and task.get('instances')==0,'poller_task_not_quiescent')
    actions=task.get('actions');need(type(actions)is list and len(actions)==1 and Path(actions[0]['path']).name.lower()=='powershell.exe'and
         actions[0]['arguments']=='-NoProfile -ExecutionPolicy Bypass -File "'+str(CONTROL/(TASK+'.ps1'))+'"','poller_task_action_changed')
    need(value['ticket_names']==['g06.json']and value['claim_names']==[GROUP+'.json'],'unexpected_or_unclaimed_ticket')
    ticket=value['ticket'];claim=value['claim']
    need(ticket.get('group_ordinal')==6 and ticket.get('group_name')==GROUP and ticket.get('execution_node')=='AQUA3060'and ticket.get('queue_source_commit')==QUEUE and
         ticket.get('scientific_producer_root')==SCIENCE and ticket.get('compiled_root_commit')==COMPILED,'original_ticket_scope')
    conditions=value['declared_condition_ids']
    need(type(conditions)is list and len(conditions)==len(set(conditions))==10 and ticket.get('condition_ids')==conditions,'original_ticket_conditions')
    need(claim.get('group_name')==GROUP and claim.get('group_ordinal')==6 and claim.get('execution_node')=='AQUA3060'and claim.get('queue_source_commit')==QUEUE and
         normalized(claim['output'])==normalized(group['output'])and normalized(group['output'])==normalized(CONTROL/'peer-main-queue236-node-n15-01'/GROUP),'original_claim_scope')
    need(value['ticket_record']==claim['ticket_record']==group['ticket_record'],'original_ticket_bytes_changed')
    # The claim is immutable and records initial false states; closure is the
    # separate actual output receipt. Never rewrite a claim to manufacture it.
    need(claim.get('finished')is False and claim.get('group_exit_observed')is False,'original_claim_was_rewritten')
    return dict(node='AQUA3060',prior_group=GROUP,original_group_preserved=True,availability_age_seconds=now-stamp,
        central_queue_changed=False,scientific_condition_changed=False,scientific_matrix_complete=False)
def native_barriers_closed(owners):
    roots=('ce7def2ee29790f77d791f5d43e3da7780ab3fb6','732244a2a3cb8c120225db88d2a6e19ebfb1a3d7')
    return (type(owners)is list and len(owners)==2 and all(type(o)is dict and o.get('root_commit')==root and o.get('finished')is True and
        type(o.get('native_owned_job'))is dict and o['native_owned_job'].get('all_processes_closed')is True for o,root in zip(owners,roots)))
def inspect_stopped_node():
    paths=[CONTROL/'peer-main-queue236-node-n15-01/result.json',SHARED/'node-result.json',SHARED/'availability.json',SHARED/'g06.json',CLAIMS/(GROUP+'.json'),
        DATA/'Experiments'/GROUP/'result.json',NODE_SOURCE/'source.json',CONTROL/(TASK+'.ps1'),SHARED.parent/'plan.json',SHARED.parent/'source-qualification.json']
    need(record(NODE_SOURCE/'source.json')['sha256']==MANIFEST_SHA,'node_source_manifest_changed')
    manifest=read(NODE_SOURCE/'source.json');need(manifest['producer_source_commit']==QUEUE and len(manifest['files'])==5,'node_source_manifest_scope')
    for row in manifest['files']:
        need(Path(row['name']).name==row['name'],'node_source_basename');p=NODE_SOURCE/row['name']
        need(record(p)=={k:row[k]for k in('bytes','sha256')},'node_source_file_changed');paths.append(p)
    need(record(NODE_SOURCE/'Run-AxonePeerMainQueueNode.py')['sha256']==NODE_SOURCE_SHA,'node_poller_source_changed')
    owner=read(paths[0]);claim=read(CLAIMS/(GROUP+'.json'));closed=Path(claim['output'])/'result.json'
    need(normalized(closed)==normalized(CONTROL/'peer-main-queue236-node-n15-01'/GROUP/'result.json'),'closed_group_output_scope');paths.append(closed)
    group=owner['groups'][0]
    plan=read(SHARED.parent/'plan.json');admission=read(SHARED.parent/'source-qualification.json')
    need(admission.get('complete')is True and admission.get('queue_source_commit')==QUEUE and admission.get('tests_passed')==9 and
         admission.get('plan_record')==record(SHARED.parent/'plan.json'),'original_queue_plan_admission')
    value=dict(owner=owner,shared_owner=read(SHARED/'node-result.json'),availability=read(SHARED/'availability.json'),task=scheduler_snapshot(),
        ticket=read(SHARED/'g06.json'),claim=claim,closed_group=read(closed),archive_group=read(DATA/'Experiments'/GROUP/'result.json'),
        ticket_names=sorted(p.name for p in SHARED.glob('g[0-9][0-9].json')),
        claim_names=sorted(p.name for p in CLAIMS.glob('peer-main-b80d969b-g*-n15-01.json')),ticket_record=record(SHARED/'g06.json'),
        declared_condition_ids=plan['groups'][5]['condition_ids'],
        process_probe=original_group_process(group['pid'],group['process_identity']['creation_filetime']))
    proof=validate(value,time.time());return value,proof,{str(p):record(p)for p in paths}
class StoppedNodeReservation:
    """The caller owns lifetime and must close every own Native Job BEFORE exit."""
    def __init__(self):self.lock=None;self.inputs=None;self.snapshot=None;self.proof=None;self.used=False
    def __enter__(self):
        need(not self.used,'reservation_is_single_use');self.used=True;candidate=exclusive_dispatch(NODE_LOCK);candidate.__enter__();self.lock=candidate
        try:self.snapshot,self.proof,self.inputs=inspect_stopped_node();return self
        except BaseException:self.__exit__(None,None,None);raise
    def check(self,*,scheduler=False):
        need(self.lock is not None and self.inputs is not None,'node_reservation_not_held')
        need(all(record(path)==ref for path,ref in self.inputs.items()),'reserved_node_inputs_changed')
        need(sorted(p.name for p in SHARED.glob('g[0-9][0-9].json'))==self.snapshot['ticket_names']and
             sorted(p.name for p in CLAIMS.glob('peer-main-b80d969b-g*-n15-01.json'))==self.snapshot['claim_names'],'new_ticket_or_claim_while_reserved')
        if scheduler:
            need(scheduler_snapshot()==self.snapshot['task'],'reserved_poller_task_changed')
        return validate(self.snapshot,time.time())
    def __exit__(self,*args):
        if self.lock is not None:
            held=self.lock;self.lock=None;held.__exit__(*args)
