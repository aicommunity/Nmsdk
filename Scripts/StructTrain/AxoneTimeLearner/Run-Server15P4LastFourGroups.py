"""Run only untouched h16-h19 after the closed h13 metadata-reader refusal."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import traceback

CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def read(p):return json.loads(Path(p).read_bytes())
def need(v,r):
    if not v:raise RuntimeError('p4_last_four_'+r)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--producer-root',required=True);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.producer_root),'scope')
    raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',a.producer_root+':Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name],creationflags=0x08000000)
    need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==raw,'unpublished_queue')
    prior=read(CTL/'p4-remaining-193-queue-01/controller/result.json')
    h13=read(CTL/'p4-remaining-193-h13-recovery-native-01/controller/result.json');job=h13['native_group_owned_job']
    group=read(DATA/'Experiments/main-native-11b4de07-h13-02/result.json')
    need(prior['finished'] is True and prior['complete'] is False and h13['finished'] is True and h13['complete'] is False and
        'main_native_group_prestart_proof_changed' in h13['error'] and job['returncode']==0 and job['all_processes_closed'] is True and
        job['descendants_terminated'] is False and group['analysis_complete'] is True and group['native_group_complete'] is True and
        group['all_owned_worker_jobs_closed'] is True and len(group['cases'])==10,'exact_closed_h13_reader_refusal')
    for row in group['cases'].values():
        native=read(row['native_pointer']['path']);need(native['status']['native_checks_passed'] is True and
            native['status']['validity']=='valid' and native['status']['process_closure']=='bound_windows_job_closed','h13_native_not_closed_valid')
    for key in (16,17,18,19):
        name=f'main-native-11b4de07-h{key:02}-01'
        need(not (DATA/'Experiments'/name).exists() and not (DATA/'Seals'/name).exists(),'group_already_touched_no_retry')
    out=a.output.resolve();need(out.is_relative_to(CTL) and not out.exists(),'fresh_output');out.mkdir()
    state=dict(kind='axone_p4_last_four_queue',schema_version=1,producer_root=a.producer_root,finished=False,complete=False,
        native_finished=[],readers_finished=[],h13_native_repeated=False,h13_reader_refusal_promoted=False,claims_released=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    children={};save()
    def start(key,phase):
        folder=CTL/f'p4-last-four-195-h{key}-{phase}-01';need(not folder.exists(),'existing_controller_no_retry');folder.mkdir()
        source=CTL/('registered-p4-supervision-192-06/source' if phase=='native' else 'p4-overlap-readers-193-01/source')
        args=[sys.executable,'-I','-S','-B',str(source/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15RegisteredP4Batch.py'),
            '--group',str(key),'--phase',phase,'--output',str(folder/'controller'),
            '--profile',str(CTL/'registered-p4-supervision-192-05/profile.json'),
            '--plan',str(CTL/'registered-p4-supervision-192-05/continuation-plan.json'),
            '--plan-bin-commit','fbd79f39ff763ed59ef4ded086a405fdcb706a40']
        if phase=='readers':args+=['--reader-producer-root','a74b618a6a614ae46e50a3b482c4204cce6fc211']
        stdout=(folder/'stdout.log').open('xb');stderr=(folder/'stderr.log').open('xb')
        child=subprocess.Popen(args,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        children[(key,phase)]=(child,stdout,stderr,folder/'controller/result.json')
        state['current_'+phase]=dict(key=key,pid=child.pid,result=str(folder/'controller/result.json'));save()
    try:
        while True:
            for item,(child,stdout,stderr,path) in list(children.items()):
                code=child.poll()
                if code is None:continue
                stdout.close();stderr.close();result=read(path)
                need(code==0 and result['finished'] is True and result['complete'] is True,'child_failed_no_retry:'+str(item))
                key,phase=item;state[phase+'_finished'].append(key);state['current_'+phase]=None;del children[item];save()
            for phase in ('native','readers'):
                pending=[k for k in (16,17,18,19) if k not in state[phase+'_finished']]
                if pending and not any(p==phase for _,p in children) and (phase=='native' or pending[0] in state['native_finished']):start(pending[0],phase)
            if len(state['native_finished'])==len(state['readers_finished'])==4:state['complete']=True;break
            time.sleep(2)
    except Exception:state['error']=traceback.format_exc()
    # Never kill a scientific child after a queue observation error.
    state['finished']=True;save();return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
