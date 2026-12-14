"""Run the single admitted h13 successor group or read it; never issue a third attempt."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import traceback


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase',choices=('native','readers'),required=True)
    for name in ('output','plan','profile'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--plan-bin-commit',required=True);p.add_argument('--reader-producer-root',required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('prestart_controller_server15')
    sys.dont_write_bytecode=True;own=Path(__file__).parent;sys.path[:0]=[str(own.parents[2]),str(own)]
    import prestart_training_recovery as r
    import run_main_matrix_case as case
    from Scripts.StructTrain.AxoneTimeLearner import main_native_group_state as native_group
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    os.environ['PATH']=str(Path(r.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');source=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
    out=a.output.resolve();r.need(out.is_relative_to(r.CTL) and not out.exists(),'controller_fresh_output');out.mkdir()
    state=dict(kind='axone_p4_prestart_recovery_controller',schema_version=1,phase=a.phase,finished=False,complete=False,
        original_training_repeated=False,primary_claims_released=False,cases=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save();common=['--source-root',str(source),'--runtime',str(data/'Runtime/11b4de07-execution-01'),
        '--cache',r'C:\Projects\nmsdk-axone-builds\11b4de07-release-01\CMakeCache.txt','--data-root',str(data),
        '--root-commit',r.ROOT,'--canonical-phase-pointer',str(data/'Seals/main-canonical-phase-11b4de07-01/pointer.archive.json'),
        '--prestart-recovery-plan',str(a.plan),'--prestart-recovery-bin-commit',a.plan_bin_commit]
    name='main-native-11b4de07-h13-02';target=data/'Experiments'/name;pointer=data/'Seals'/name/'pointer.archive.json'
    seal=case.h.load('prestart_controller_archive',own/'Seal-Server15Attempt.py')
    try:
        if a.phase=='native':
            r.need(not target.exists() and not pointer.exists(),'controller_existing_successor_no_retry')
            with OwnedWorker(python=sys.executable,entry=own/'run_main_native_group.py',arguments=[*common,
                '--output',str(target),'--condition-ids',*r.IDS,'--registered-supervision-profile',str(a.profile)],
                output=data/'Reviews'/(name+'-prestart-193-job-01'),memory_bytes=14*1024**3,
                maximum_processes=64,maximum_wall_seconds=90000) as w:job=w.wait()
            state['native_group_owned_job']=job;save()
            r.need(job['all_processes_closed'] is True and job['returncode']==0 and not job['descendants_terminated'],
                'controller_successor_failed_no_retry')
            native_group.verify(data,pointer,seal,r.ROOT,source)
        else:
            native_group.verify(data,pointer,seal,r.ROOT,source)
            for selected in r.IDS:
                with OwnedWorker(python=sys.executable,entry=own/'run_main_matrix_case.py',arguments=[*common,
                    '--condition-id',selected,'--native-preexecuted','--native-group-pointer',str(pointer),
                    '--auxiliary-producer-root',a.reader_producer_root],
                    output=data/'Reviews'/('prestart-193-reader-'+selected),memory_bytes=10*1024**3,
                    maximum_processes=16,maximum_wall_seconds=15000) as w:job=w.wait()
                state['last_reader_job']=job;save()
                r.need(job['all_processes_closed'] is True and job['returncode']==0 and not job['descendants_terminated'],
                    'controller_reader_failed_no_native_retry')
                attempt=r.successor(r.IDS[selected]);pipeline=data/'Experiments'/('pipeline-'+attempt)/'result.json'
                result=r.read(pipeline)
                r.need(result['analysis_complete'] is True and result['native_preexecuted'] is True and
                    result['prestart_recovery']['original_attempt_id']==r.IDS[selected],'controller_independent_reader_scope')
                state['cases'].append(dict(case_id=selected,native_pointer=result['native_pointer']['path'],
                    analysis_pointer=result['analysis_pointer']['path'],training_complete=result['training_complete'],
                    training_state=result['training_state'],presentations=result['presentations']));save()
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();print(json.dumps(state));return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
