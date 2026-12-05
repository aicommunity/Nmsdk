"""One declared remaining P4 group or its independent readers; no Native retry."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import socket
import sys
import traceback

CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
PLAN_BIN='9866442853255563a92fd9c99fb5a88b798812ef'
PLAN_NAME='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/registered-supervision-v1/plan.json'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group',type=int,choices=range(13,20),required=True)
    p.add_argument('--phase',choices=('native','readers'),required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--profile',type=Path,required=True);p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--plan-bin-commit',default=PLAN_BIN)
    p.add_argument('--reader-producer-root');a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('registered_p4_batch_server15')
    sys.dont_write_bytecode=True;own=Path(__file__).parent
    sys.path[:0]=[str(own.parents[2]),str(own)]
    import registered_capture_supervision as r
    import run_main_matrix_case as case
    import run_main_matrix_batch as serial
    from Scripts.StructTrain.AxoneTimeLearner import main_native_group_state as native_group
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    os.environ['PATH']=str(Path(r.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    import subprocess
    r.need(re.fullmatch('[0-9a-f]{40}',a.plan_bin_commit),'registered_p4_batch_exact_plan_commit')
    raw=subprocess.check_output([r.GIT,'-C',str(r.CACHE/'Bin'),'show',a.plan_bin_commit+':'+PLAN_NAME],creationflags=0x08000000)
    r.need(a.plan.read_bytes().replace(b'\r\n',b'\n')==raw,'registered_p4_batch_unpublished_plan')
    plan=json.loads(raw);profile=r.read(a.profile)
    r.need(plan['runtime_execution_allowed'] is True and plan['new_training_conditions'] in (60,70) and
        len(plan['cases'])==plan['new_training_conditions']==10*len(plan['groups']) and
        plan['profile_template']==profile and plan['actor_root_commit']==profile['actor_root_commit'],
        'registered_p4_batch_exact_admitted_plan')
    group=next(v for v in plan['groups'] if v['ordinal']==a.group);ids=group['condition_ids']
    out=a.output.resolve();r.need(out.is_relative_to(CTL) and not out.exists(),'registered_p4_batch_fresh_controller');out.mkdir()
    state=dict(kind='axone_registered_p4_batch_controller',schema_version=1,group=a.group,phase=a.phase,
        finished=False,complete=False,previous_training_repeated=False,cases=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    common=['--source-root',str(SDK),'--runtime',str(DATA/'Runtime/11b4de07-execution-01'),
        '--cache',r'C:\Projects\nmsdk-axone-builds\11b4de07-release-01\CMakeCache.txt',
        '--data-root',str(DATA),'--root-commit',r.COMPILED,
        '--canonical-phase-pointer',str(DATA/'Seals/main-canonical-phase-11b4de07-01/pointer.archive.json')]
    group_id=f'main-native-11b4de07-h{a.group:02}-01';target=DATA/'Experiments'/group_id;pointer=DATA/'Seals'/group_id/'pointer.archive.json'
    seal=case.h.load('registered_p4_batch_archive',own/'Seal-Server15Attempt.py')
    try:
        if a.phase=='native':
            r.need(not target.exists() and not pointer.exists(),'registered_p4_batch_existing_group_no_retry')
            with OwnedWorker(python=sys.executable,entry=own/'run_main_native_group.py',arguments=[*common,
                '--output',str(target),'--condition-ids',*ids,'--registered-supervision-profile',str(a.profile)],
                output=DATA/'Reviews'/(group_id+'-registered-192-job-01'),memory_bytes=14*1024**3,
                maximum_processes=64,maximum_wall_seconds=90000) as w:job=w.wait()
            state['native_group_owned_job']=job;save()
            r.need(job['all_processes_closed'] is True and job['returncode']==0 and not job['descendants_terminated'],
                'registered_p4_batch_native_failure_no_retry')
            native_group.verify(DATA,pointer,seal,r.COMPILED,SDK)
        else:
            native_group.verify(DATA,pointer,seal,r.COMPILED,SDK)
            for selected in ids:
                arguments=[*common,'--condition-id',selected,'--native-preexecuted','--native-group-pointer',str(pointer)]
                if a.reader_producer_root:arguments+=['--auxiliary-producer-root',a.reader_producer_root]
                with OwnedWorker(python=sys.executable,entry=own/'run_main_matrix_case.py',arguments=arguments,
                    output=DATA/'Reviews'/('registered-192-reader-'+selected),memory_bytes=10*1024**3,
                    maximum_processes=16,maximum_wall_seconds=15000) as w:job=w.wait()
                state['last_reader_job']=job;save()
                r.need(job['all_processes_closed'] is True and job['returncode']==0 and not job['descendants_terminated'],
                    'registered_p4_batch_reader_failed_no_native_retry')
                from types import SimpleNamespace
                context=case.context(SimpleNamespace(source_root=SDK,runtime=DATA/'Runtime/11b4de07-execution-01',
                    cache=Path(common[common.index('--cache')+1]),data_root=DATA,root_commit=r.COMPILED,
                    condition_id=selected,canonical_phase_pointer=Path(common[-1])))
                row=serial.completed(context,selected,r.COMPILED);r.need(row is not None,'registered_p4_batch_missing_independent_analysis')
                state['cases'].append(row);save()
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();print(json.dumps(state));return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
