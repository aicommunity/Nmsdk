"""Run the frozen bound P6 matrix after its already completed CPP25 admission."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
ROOT='0e7b1271b5339578553c04e29d41995f4ad7f8fa'
BIN='552278c42bfce4ccde6b05bd70a5d0ba923fe7a6'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0e7b1271')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--producer-root',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--last-group',type=int,choices=range(26),default=0)
    a=p.parse_args()
    assert os.name=='nt' and socket.gethostname().upper()=='AQUA3060'
    sys.dont_write_bytecode=True
    sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
    import bind_main_axone_evaluation as binder
    import generate_main_axone_evaluation_source as generator
    git=binder.GIT
    os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
    declared=subprocess.check_output([git,'-C',str(CACHE),'show',a.producer_root+':'+SCRIPTS+Path(__file__).name],creationflags=0x08000000)
    assert declared==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    out=a.output.resolve()
    assert out.is_relative_to(CTL) and not out.exists()
    out.mkdir(parents=True)
    state=dict(kind='axone_accepted_bound_main_p6_matrix_owner',schema_version=1,
        producer_root=a.producer_root,root_commit=ROOT,bin_commit=BIN,last_group_requested=a.last_group,
        finished=False,complete=False,build_repeated=False,cpp_admission_repeated=False,
        training_repeated=False,phase='accepted_admission_readback')
    def read(path):return json.loads(Path(path).read_bytes())
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        previous=read(CTL/'bound-main-p6-artifacts-205-01/controller/result.json')
        job=previous['bound_admission_owned_job']
        assert job['execution']=='completed' and job['returncode']==0 and job['validity']=='valid'
        assert job['all_processes_closed'] and not job['descendants_terminated']
        assert previous['root_commit']==ROOT and previous['bin_commit']==BIN
        assert previous['phase']=='main_p6_matrix_26x10' and previous['finished'] and not previous['complete']
        failed=previous['matrix_owned_job']
        assert failed['returncode']==1 and failed['all_processes_closed'] and not failed['descendants_terminated']
        old=CTL/'main-evaluation-matrix-0e7b1271-01/controller'
        assert not old.exists()
        error=(DATA/'Reviews/main-evaluation-matrix-0e7b1271-01/stderr.log').read_text()
        assert 'FileNotFoundError' in error and 'out.mkdir()' in error and str(old) in error.replace('\\\\','\\')
        before=source_closure(SDK)
        assert before['root']['head']==ROOT and before['Bin']['head']==BIN
        assert all(v['status']=='' for v in before.values())
        seal=binder.h.load('accepted_bound_p6_archive',SDK/SCRIPTS/'Seal-Server15Attempt.py')
        pointer=Path(previous['bound_admission_pointer']).resolve(strict=True)
        admitted,proof=binder.declaration_admission(SDK,SDK,ROOT,DATA,pointer,seal,generator)
        assert admitted['manifest']['sha256']==previous['bound_admission_manifest_sha256']
        state.update(bound_admission_pointer=str(pointer),bound_admission_manifest_sha256=admitted['manifest']['sha256'],
            bound_admission_readback=proof,original_matrix_pre_dispatch_failure_preserved=True)
        # The frozen matrix intentionally creates only its final output directory.
        # Prepare its parent here; retain the earlier failed owner unchanged.
        matrix_out=out/'matrix/controller'
        matrix_out.parent.mkdir()
        args=['--source-root',str(SDK),'--data-root',str(DATA),
            '--runtime',str(DATA/'Runtime/0e7b1271-main-p6-projection-01'),
            '--cache',r'C:\Projects\nmsdk-axone-builds\0e7b1271-main-p6-release-01\CMakeCache.txt',
            '--output',str(matrix_out),'--plan',str(SDK/'Bin'/matrix.PLAN),
            '--root-commit',ROOT,'--producer-root',ROOT,'--plan-bin-commit',BIN,'--last-group',str(a.last_group)]
        state['phase']='actual_main_p6_matrix';save()
        with OwnedWorker(python=sys.executable,entry=SDK/SCRIPTS/'Run-Server15MainEvaluationMatrix.py',arguments=args,
            output=DATA/'Reviews'/out.name,memory_bytes=28*1024**3,maximum_processes=64,maximum_wall_seconds=4*86400)as worker:
            job=worker.wait()
        state['matrix_owned_job']=job;save()
        assert job['execution']=='completed' and job['returncode']==0 and job['validity']=='valid'
        assert job['all_processes_closed'] and not job['descendants_terminated']
        result=read(matrix_out/'result.json')
        groups=list(range(a.last_group+1))
        assert result['finished'] and result['complete'] and result['full_matrix_complete']==(a.last_group==25)
        assert result['native_finished']==groups and result['readers_finished']==groups
        assert source_closure(SDK)==before
        state.update(complete=True,full_matrix_complete=result['full_matrix_complete'],
            completed_groups=len(groups),remaining_groups=26-len(groups),phase='requested_main_p6_groups_complete')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save()
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
