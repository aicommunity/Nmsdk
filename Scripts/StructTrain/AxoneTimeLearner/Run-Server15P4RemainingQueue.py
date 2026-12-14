"""One native group and one independent reader; never retry a model or release a claim."""
from __future__ import annotations
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

CTL=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def read(path):return json.loads(Path(path).read_bytes())
def need(v,r):
    if not v:raise RuntimeError('p4_remaining_queue_'+r)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--external-owners',type=Path,required=True);p.add_argument('--producer-root',required=True);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK));os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    name='Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name
    raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',a.producer_root+':'+name],creationflags=0x08000000)
    need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==raw,'unpublished_controller')
    owners_path=a.external_owners.resolve(strict=True);owners_bytes=owners_path.read_bytes();owners=read(owners_path)
    need(set(owners)=={'native15','reader14'},'external_owner_inventory')
    out=a.output.resolve();need(out.is_relative_to(CTL) and not out.exists(),'fresh_controller');out.mkdir()
    api=_Windows();open_process=C.WinDLL('kernel32',use_last_error=True).OpenProcess
    open_process.restype=W.HANDLE;open_process.argtypes=[W.DWORD,W.BOOL,W.DWORD]
    def alive(record):
        h=open_process(0x1000|0x100000,False,record['pid'])
        try:return bool(h and api.running(h) and api.identity(h)==record['identity'])
        finally:
            if h:api.close(h)
    externals={'native15':CTL/'registered-p4-192-h15-native-01/controller/result.json',
        'reader14':CTL/'registered-p4-193-h14-readers-01/controller/result.json'}
    state=dict(kind='axone_p4_remaining_native_reader_queue',schema_version=1,finished=False,complete=False,
        producer_root=a.producer_root,original_training_repeated=False,primary_claims_released=False,
        external_owner_sha256=hashlib.sha256(owners_bytes).hexdigest(),native_finished=[],readers_finished=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    # Each child owns its own bounded native/reader jobs. There is deliberately
    # no whole-queue timer that could interrupt a later Train presentation.
    children={};completed=set();save()
    common_plan=['--profile',str(CTL/'registered-p4-supervision-192-05/profile.json'),
        '--plan',str(CTL/'registered-p4-supervision-192-05/continuation-plan.json'),
        '--plan-bin-commit','fbd79f39ff763ed59ef4ded086a405fdcb706a40']
    def start(key,phase):
        label='p4-remaining-193-'+str(key)+'-'+phase+'-01';folder=CTL/label
        need(not folder.exists(),'existing_controller_no_retry:'+label);folder.mkdir()
        target=folder/'controller'
        if key=='h13-recovery':
            script=Path(__file__).parent/'Run-Server15P4PrestartRecovery.py'
            args=['--phase',phase,'--output',str(target),'--plan',str(CTL/'prestart-recovery-193-01/preparation/plan.json'),
                '--plan-bin-commit','3741a7aa2df6ee6571c4303bac48090e1011dae9',
                '--profile',str(CTL/'prestart-recovery-193-02/profile.json'),
                '--reader-producer-root','a74b618a6a614ae46e50a3b482c4204cce6fc211']
        else:
            directory='registered-p4-supervision-192-06/source' if phase=='native' else 'p4-overlap-readers-193-01/source'
            script=CTL/directory/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15RegisteredP4Batch.py'
            args=['--group',str(key),'--phase',phase,'--output',str(target),*common_plan]
            if phase=='readers':args+=['--reader-producer-root','a74b618a6a614ae46e50a3b482c4204cce6fc211']
        stdout=(folder/'stdout.log').open('xb');stderr=(folder/'stderr.log').open('xb')
        child=subprocess.Popen([sys.executable,'-I','-S','-B',str(script),*args],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        identity=api.identity(child._handle);children[(key,phase)]=dict(child=child,stdout=stdout,stderr=stderr,path=target/'result.json')
        state['current_'+phase]=dict(key=key,pid=child.pid,identity=identity,result=str(target/'result.json'));save()
    native_order=['h13-recovery',16,17,18,19];reader_order=[15,'h13-recovery',16,17,18,19]
    try:
        while True:
            need(owners_path.read_bytes()==owners_bytes,'external_owner_packet_changed')
            for key,path in externals.items():
                if key in completed:continue
                try:r=read(path)
                except (FileNotFoundError,json.JSONDecodeError):r=None
                if r and r['finished']:
                    need(r['complete'] is True,'external_failed_without_retry:'+key);completed.add(key)
                    (state['native_finished'] if key=='native15' else state['readers_finished']).append(15 if key=='native15' else 14);save()
                else:need(alive(owners[key]),'external_owner_not_live_and_not_terminal:'+key)
            for item,record in list(children.items()):
                code=record['child'].poll()
                if code is None:continue
                record['stdout'].close();record['stderr'].close();r=read(record['path'])
                need(code==0 and r['finished'] is True and r['complete'] is True,'child_failed_without_retry:'+str(item))
                key,phase=item;(state['native_finished'] if phase=='native' else state['readers_finished']).append(key)
                state['current_'+phase]=None;del children[item];save()
            if 'native15' in completed and not any(phase=='native' for _,phase in children):
                pending=[k for k in native_order if k not in state['native_finished']]
                if pending:start(pending[0],'native')
            if 'reader14' in completed and not any(phase=='readers' for _,phase in children):
                pending=[k for k in reader_order if k not in state['readers_finished']]
                if pending and pending[0] in state['native_finished']:start(pending[0],'readers')
            if set(state['native_finished'])=={15,*native_order} and set(state['readers_finished'])=={14,*reader_order}:
                state['complete']=True;break
            time.sleep(2)
    except Exception:state['error']=traceback.format_exc()
    # A queue observation error never terminates a still-owned scientific job.
    state['finished']=True;save();print(json.dumps(state));return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
