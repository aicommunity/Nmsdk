"""Wait for real g00 review, then finish the same matrix in bounded batches.

Each new frozen controller strictly reuses sealed previous work. An incomplete
or failed existing attempt stops the queue; no Native/Train retries are added.
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
import traceback
from pathlib import Path

CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
BIN='a1942bd6b9caeb35397682ad85026f51e6806328'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def read(path):return json.loads(Path(path).read_bytes())
def natural(job):
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] and not job['descendants_terminated']


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--producer-root',required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    assert os.name=='nt' and socket.gethostname().upper()=='AQUA3060'
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    sys.dont_write_bytecode=True
    raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',a.producer_root+':'+SCRIPTS+Path(__file__).name],creationflags=0x08000000)
    assert raw==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    out=a.output.resolve()
    assert out.is_relative_to(CTL) and not out.exists()
    out.mkdir(parents=True)
    sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
    import bind_main_axone_evaluation as binder
    import generate_main_axone_evaluation_source as generator
    state=dict(kind='axone_main_p6_after_real_first_group',schema_version=1,root_commit=ROOT,
        producer_root=a.producer_root,finished=False,complete=False,phase='waiting_for_real_first_group',
        training_repeated=False,native_retries_allowed=False,claims_released=False,batches=[],
        last_groups=[3,7,11,15,19,23,25],completed_groups=0)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        owner_path=CTL/'compiled-bound-p6-211-source-01/result.json'
        deadline=time.monotonic()+3*86400
        while True:
            owner=read(owner_path)
            assert owner['root_commit']=='17aec294f463fef760c68205fdb48322ae321496'
            if owner['finished']:break
            assert time.monotonic()<deadline,'first_group_wait_expired_without_relaunch'
            time.sleep(30)
        assert owner['complete'],'original_first_group_owner_failed_no_automatic_retry'
        natural(owner['continuation_owned_job'])
        previous=read(CTL/'compiled-bound-p6-211-01/controller/result.json')
        assert previous['finished'] and previous['complete'] and previous['root_commit']==ROOT
        assert previous['completed_main_p6_groups']==1 and previous['remaining_main_p6_groups']==25
        natural(previous['matrix_owned_job'])
        first_matrix=read(CTL/'compiled-bound-p6-211-01/controller/matrix/controller/result.json')
        assert first_matrix['complete'] and first_matrix['native_finished']==first_matrix['readers_finished']==[0]
        assert not first_matrix['full_matrix_complete']
        seal=binder.h.load('main_p6_continuation_archive',SDK/SCRIPTS/'Seal-Server15Attempt.py')
        pointer=Path(previous['admission_pointer']).resolve(strict=True)
        admitted,proof=binder.declaration_admission(SDK,SDK,ROOT,DATA,pointer,seal,generator)
        assert admitted['manifest']['sha256']==previous['admission_manifest_sha256']
        review=DATA/'Seals'/('main-eval-first-group-review-'+ROOT[:8]+'-01')/'pointer.archive.json'
        state['first_group_review']=matrix.verify_review(DATA,review,seal,ROOT,first_matrix['plan_record'])
        before=source_closure(SDK)
        assert before['root']['head']==ROOT and before['Bin']['head']==BIN
        assert all(v['status']=='' for v in before.values())
        state.update(completed_groups=1,phase='remaining_matrix_bounded_batches',admission_readback=proof)
        save()
        for last in state['last_groups']:
            folder=out/('through-g'+str(last).zfill(2))
            folder.mkdir()
            target=folder/'controller'
            args=['--source-root',str(SDK),'--data-root',str(DATA),
                '--runtime',str(DATA/'Runtime/0af2f8e0-main-p6-projection-01'),
                '--cache',r'C:\Projects\nmsdk-axone-builds\0af2f8e0-main-p6-release-01\CMakeCache.txt',
                '--output',str(target),'--plan',str(SDK/'Bin'/matrix.PLAN),
                '--root-commit',ROOT,'--producer-root',ROOT,'--plan-bin-commit',BIN,'--last-group',str(last)]
            state['current_last_group']=last;save()
            with OwnedWorker(python=sys.executable,entry=SDK/SCRIPTS/'Run-Server15MainEvaluationMatrix.py',arguments=args,
                output=DATA/'Reviews'/('main-eval-through-g'+str(last).zfill(2)+'-0af2f8e0-01'),
                memory_bytes=28*1024**3,maximum_processes=64,maximum_wall_seconds=2*86400) as worker:job=worker.wait()
            state['batches'].append(dict(last_group=last,job=job,result=str(target/'result.json')));save();natural(job)
            result=read(target/'result.json');groups=list(range(last+1))
            assert result['finished'] and result['complete'] and result['full_matrix_complete']==(last==25)
            assert result['native_finished']==result['readers_finished']==groups
            assert source_closure(SDK)==before
            state['completed_groups']=last+1;save()
        state.update(complete=True,full_matrix_complete=True,phase='all_260_native_and_readers_complete')
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True;save()
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
