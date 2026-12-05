"""Admit the completed 0af build, preserving its identified telemetry cleanup."""
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
BIN='a1942bd6b9caeb35397682ad85026f51e6806328'
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value,reason):
    if not value:raise ValueError('compiled_bound_p6_'+reason)


def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    import hashlib
    raw=Path(path).read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def metadata(stage,commands,job,before,after,attempt,controller,owner,current):
    need(stage.get('root_commit')==ROOT and stage.get('finished')is True and stage.get('complete')is True and
        stage.get('full_sdk_compiled')is True and stage.get('models_executed')is False,'completed_build_stage')
    need(commands.get('completed')is True and commands.get('error')is None and
        all(commands.get(k)==0 for k in ('configure_exit','build_exit','deployment_exit'))and
        len(commands.get('preflight_exits',[]))==3 and all(r['exit_code']==0 for r in commands['preflight_exits']),
        'all_compiler_commands_zero')
    need(job.get('job_name')==r'Local\AxoneWorker-7313260b-7698-43bb-85b4-62275fa2efac'and
        job.get('execution')=='descendants_remaining'and job.get('validity')=='valid'and job.get('returncode')==1 and
        job.get('all_processes_closed')is True and job.get('descendants_terminated')is True and
        job.get('descendants_at_main_exit')==[17188]and job.get('job_pids_after_main_signal')==[17188],'exact_closed_build_job')
    expected=[dict(pid=17188,executable=r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\vctip.exe',
        creation_filetime='134409348505227562')]
    need(controller.get('kind')=='axone_bound_main_p6_build_with_auxiliary_drain'and controller.get('root_commit')==ROOT and
        controller.get('finished')is True and controller.get('complete')is False and controller.get('models_executed')is False and
        controller.get('build_profile_returncode')==0 and controller.get('phase')=='waiting_for_actual_owned_auxiliaries'and
        controller.get('observed_actual_auxiliaries')==expected and controller.get('auxiliary_pids_current')==[17188]and
        len(controller.get('ten_first_execution_proofs',[]))==10 and
        controller.get('error','').endswith('AssertionError: owned_build_auxiliaries_did_not_close_naturally\n'),
        'exact_identified_telemetry_wait_failure')
    need(before==after and before.get('bound_conditions')==260 and before.get('source_closure')==current and
        current['root']['head']==ROOT and current['Bin']['head']==BIN and all(v.get('status')==''for v in current.values()),
        'unchanged_compiled_source')
    need(attempt.get('root_commit')==ROOT and attempt.get('vc_tools_version')=='14.40.33807'and
        attempt.get('vcpkg_commit')=='5cad485d1ddb649c8fa1022bf0b3908555e6e6ba'and attempt.get('jobs')==6,
        'exact_compiled_profile')
    need(owner.get('root_commit')==ROOT and owner.get('finished')is True and owner.get('complete')is False and
        owner.get('phase')=='actual_first_start_preflight_and_full_build'and owner.get('build_owned_job')==job,
        'original_owner_failure_preserved')
    return dict(compiled_files_admitted=True,build_repeated=False,original_failure_promoted=False,
        original_build_cleanup_forced=True,identified_auxiliary='MSVC vctip.exe',
        scientific_native_executed_by_build=False,new_cpp25_still_required=True)


def evidence(current):
    stage=CTL/'bound-main-p6-build-0af2f8e0-01';build=DATA/'Builds/build-main-p6-0af2f8e0-01'
    paths=[stage/'state.json',build/'build-result.json',DATA/'Reviews/bound-main-p6-build-0af2f8e0-01/result.json',
        stage/'source-before.json',stage/'source-after.json',build/'build-attempt.json',
        CTL/'bound-main-p6-209-run-03/build-controller/result.json',CTL/'bound-main-p6-209-run-03/result.json']
    result=metadata(*[read(p)for p in paths],current);result['records']=[record(p)for p in paths];return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','server15')
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','');sys.dont_write_bytecode=True
    raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',a.producer_root+':'+SCRIPTS+Path(__file__).name],creationflags=0x08000000)
    need(raw==Path(__file__).read_bytes().replace(b'\r\n',b'\n'),'published_controller')
    out=a.output.resolve();need(out.is_relative_to(CTL)and not out.exists(),'fresh_output');out.mkdir(parents=True)
    sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
    import bind_main_axone_evaluation as binder
    import generate_main_axone_evaluation_source as generator
    state=dict(kind='axone_compiled_bound_p6_continuation',schema_version=1,root_commit=ROOT,producer_root=a.producer_root,
        finished=False,complete=False,phase='compiled_artifact_readback',build_repeated=False,training_repeated=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    def natural(job):
        need(job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and
            job['all_processes_closed']and not job['descendants_terminated'],'actual_worker_not_naturally_successful')
    save()
    try:
        before=source_closure(SDK);state['compiled_artifact_admission']=evidence(before);save()
        original=DATA/'Runtime/0af2f8e0-main-p6-release-01';runtime=DATA/'Runtime/0af2f8e0-main-p6-projection-01'
        need(not runtime.exists(),'existing_runtime_projection_no_automatic_replay');full=inventory(original)
        excluded={k:v for k,v in full.items()if k.startswith('Lib.CMake/')and k.lower().endswith('.lib')}
        selected={k:v for k,v in full.items()if k not in excluded};need(bool(excluded),'static_archive_projection_inventory')
        runtime.mkdir()
        for name in selected:
            target=runtime/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original/name,target)
        need(inventory(runtime)==selected and inventory(original)==full,'runtime_projection_changed')
        (out/'runtime-projection.json').write_text(json.dumps(dict(original=str(original),projection=str(runtime),copied=selected,excluded=excluded),indent=2)+'\n')
        cache=Path(r'C:\Projects\nmsdk-axone-builds\0af2f8e0-main-p6-release-01\CMakeCache.txt')
        attempt=DATA/'NativeChecks/main-evaluation-admission-full-0af2f8e0-01';need(not attempt.exists(),'existing_cpp25_no_retry')
        state['phase']='actual_new_binary_cpp25';save()
        args=['--source-root',str(SDK),'--runtime',str(runtime),'--cache',str(cache),
            '--protocol',str(SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-bound-admission-v1.json'),
            '--data-root',str(DATA),'--output',str(attempt),'--archive-id',binder.h.ARCHIVE,'--expected-root-commit',ROOT,
            '--wall-seconds','1800','--memory-bytes',str(2*1024**3)]
        with OwnedWorker(python=sys.executable,entry=SDK/SCRIPTS/'Run-Server15NativeGate.py',arguments=args,
            output=DATA/'Reviews/compiled-bound-p6-211-cpp25-01',memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=2100)as worker:job=worker.wait()
        state['admission_owned_job']=job;save();natural(job)
        seal=binder.h.load('compiled_bound_p6_archive',SDK/SCRIPTS/'Seal-Server15Attempt.py')
        with redirect_stdout(io.StringIO()):seal.seal(SimpleNamespace(data_root=DATA,archive_id=binder.h.ARCHIVE,
            attempt=attempt,role='native',seal_id=attempt.name,maximum_bytes=256*1024**2,maximum_files=1000))
        pointer=DATA/'Seals'/attempt.name/'pointer.archive.json'
        admitted,proof=binder.declaration_admission(SDK,SDK,ROOT,DATA,pointer,seal,generator)
        need(state['compiled_artifact_admission']==evidence(source_closure(SDK)),'original_build_evidence_changed')
        state.update(admission_pointer=str(pointer),admission_manifest_sha256=admitted['manifest']['sha256'],
            admission_readback=proof,phase='first_main_group_and_independent_readers');save()
        matrix_out=out/'matrix/controller';matrix_out.parent.mkdir()
        args=['--source-root',str(SDK),'--data-root',str(DATA),'--runtime',str(runtime),'--cache',str(cache),
            '--output',str(matrix_out),'--plan',str(SDK/'Bin'/matrix.PLAN),'--root-commit',ROOT,
            '--producer-root',ROOT,'--plan-bin-commit',BIN,'--last-group','0']
        with OwnedWorker(python=sys.executable,entry=SDK/SCRIPTS/'Run-Server15MainEvaluationMatrix.py',arguments=args,
            output=DATA/'Reviews/compiled-bound-p6-211-matrix-01',memory_bytes=28*1024**3,maximum_processes=64,maximum_wall_seconds=4*86400)as worker:job=worker.wait()
        state['matrix_owned_job']=job;save();natural(job);value=read(matrix_out/'result.json')
        need(value['complete']and value['native_finished']==[0]and value['readers_finished']==[0]and not value['full_matrix_complete'],
            'real_first_group_required')
        need(source_closure(SDK)==before,'compiled_source_changed')
        state.update(complete=True,full_matrix_complete=False,completed_main_p6_groups=1,remaining_main_p6_groups=25)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1


if __name__=='__main__':raise SystemExit(main())
