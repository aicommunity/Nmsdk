"""Read the already captured h13-02; keep its former controller refusal and Train."""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ACTORS=CTL/'prestart-recovery-193-03/source'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
ROOT='11b4de07979ee7cf3f16d844e80a670a31b5f70a'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--producer-root',required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('closed_h13_server15')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(ACTORS),str(ACTORS/SCRIPTS)]
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    import run_main_matrix_case as case
    import prestart_training_recovery as recovery
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    for name in (Path(__file__).name,'closed_prestart_group_state.py'):
        raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',a.producer_root+':'+SCRIPTS+name],creationflags=0x08000000)
        case.h.need(Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n')==raw,'closed_h13_unpublished_reader')
    spec=importlib.util.spec_from_file_location('closed_h13_group_reader',Path(__file__).with_name('closed_prestart_group_state.py'))
    group=importlib.util.module_from_spec(spec);spec.loader.exec_module(group)
    out=a.output.resolve();case.h.need(out.is_relative_to(CTL) and not out.exists(),'closed_h13_fresh_output');out.mkdir()
    state=dict(kind='axone_closed_h13_reader_controller',schema_version=1,producer_root=a.producer_root,finished=False,
        complete=False,new_training=False,original_controller_failure_promoted=False,cases=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save();source=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
    seal=case.h.load('closed_h13_archive',ACTORS/SCRIPTS/'Seal-Server15Attempt.py')
    pointer=DATA/'Seals/main-native-11b4de07-h13-02/pointer.archive.json'
    try:
        state['closed_group_readback']=group.verify(DATA,pointer,seal,ROOT,source);save()
        for selected in recovery.IDS:
            args=['--source-root',str(source),'--runtime',str(DATA/'Runtime/11b4de07-execution-01'),
                '--cache',r'C:\Projects\nmsdk-axone-builds\11b4de07-release-01\CMakeCache.txt',
                '--data-root',str(DATA),'--root-commit',ROOT,'--condition-id',selected,'--analysis-only','--analysis-number','2',
                '--canonical-phase-pointer',str(DATA/'Seals/main-canonical-phase-11b4de07-01/pointer.archive.json'),
                '--prestart-recovery-plan',str(CTL/'prestart-recovery-193-01/preparation/plan.json'),
                '--prestart-recovery-bin-commit','3741a7aa2df6ee6571c4303bac48090e1011dae9',
                '--auxiliary-producer-root','a74b618a6a614ae46e50a3b482c4204cce6fc211']
            with OwnedWorker(python=sys.executable,entry=ACTORS/SCRIPTS/'run_main_matrix_case.py',arguments=args,
                output=DATA/'Reviews'/('closed-h13-195-reader-'+selected),memory_bytes=10*1024**3,
                maximum_processes=16,maximum_wall_seconds=15000) as w:job=w.wait()
            state['last_reader_job']=job;save()
            case.h.need(job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'],'closed_h13_reader_failed_no_native_retry')
            attempt=recovery.successor(recovery.IDS[selected])
            pipeline=DATA/'Experiments'/('pipeline-'+attempt+'-audit-02')/'result.json';result=recovery.read(pipeline)
            case.h.need(result['analysis_complete'] and result['analysis_only'] and not result['native_controller_started'],
                'closed_h13_independent_reader_scope')
            state['cases'].append(dict(case_id=selected,native_pointer=result['native_pointer']['path'],
                analysis_pointer=result['analysis_pointer']['path'],training_complete=result['training_complete'],
                training_state=result['training_state'],presentations=result['presentations']));save()
        state['closed_group_readback_after']=group.verify(DATA,pointer,seal,ROOT,source)
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
