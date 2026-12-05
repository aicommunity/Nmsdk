"""Run actual serial plus ten M4 controls after the closed full 25-test admission."""
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace

ROOT='3b311fbefe3e79be936a25271cb6a2340bc5e0f7'
PROTOTYPE='9920b007be486a98d5bc45c00c2149504b097f96'
ADMISSION_PRODUCER='fadbdc4a6749adca271e6c447a3fc3aa4251ff9a'
CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(v,reason):
    if not v:raise RuntimeError('p6_post_admission_'+reason)


def read(path):return json.loads(Path(path).read_bytes())


def natural(job):
    need(job.get('execution')=='completed' and job.get('validity')=='valid' and
        type(job.get('returncode')) is int and job['returncode']==0 and
        job.get('all_processes_closed') is True and job.get('descendants_terminated') is False,
        'natural_owned_job_required')


def admission_ready(controller=None,owned_job=None,producer=ADMISSION_PRODUCER):
    controller=controller or CTL/'p6-after-build-197-02/controller/result.json'
    owned_job=owned_job or CTL/'p6-admission-197-source-02/controller-owned-worker.json'
    try:state=read(controller)
    except (FileNotFoundError,json.JSONDecodeError):return False
    need(state.get('kind')=='axone_p6_after_build_admission_controller' and state.get('root_commit')==ROOT and
        state.get('producer_root')==producer,'exact_admission_controller_required')
    if state.get('finished') is not True:return False
    need(state.get('complete') is True and state.get('native_checks_passed')==25 and
        state.get('phase')=='25_cpp_admission_complete_main_p6_pending','admission_failed_no_control')
    try:
        job=read(owned_job)
        prepared=read(CTL/'p6-binding-prototype-199-01/source-after.json')
        prepare_job=read(CTL/'p6-binding-prototype-199-01/owned-worker.json')
    except (FileNotFoundError,json.JSONDecodeError):return False
    natural(job);natural(prepare_job)
    need(prepared.get('analysis_complete') is True and prepared['source_closure']['root']['head']==PROTOTYPE and
        prepared.get('cpp_and_production_libraries_unchanged') is True,'prepared_prototype_required')
    return not (DATA/'Locks/native-worker.lock.group-active.json').exists()


def prestart_second_execution(data):
    prior=data/'Experiments/native-group-control-3b311fbe-execution-01'
    value=read(prior/'result.json')
    need({p.name for p in prior.iterdir()}=={'result.json'} and
        value.get('kind')=='axone_native_group_control_execution' and value.get('root_commit')==ROOT and
        value.get('analysis_complete') is False and value.get('native_controls_complete') is False and value.get('cases')=={} and
        value.get('error','').endswith('RuntimeError: native_control_aggregate_disk_preflight\n'),
        'finite_prestart_disk_refusal_required')
    for suffix in ['s0',*['p'+str(i)for i in range(10)]]:
        name='ngc-3b311fbe-'+suffix+'-01'
        need(not (data/'NativeChecks'/name).exists() and not (data/'Seals'/name).exists() and
            not (data/'Runtime'/('ngc-3b311fbe-'+suffix)).exists(),'no_prior_control_native_or_runtime_allowed')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--producer-root',required=True)
    p.add_argument('--admission-controller',type=Path);p.add_argument('--admission-owned-job',type=Path)
    p.add_argument('--admission-producer-root');p.add_argument('--runtime',type=Path)
    p.add_argument('--execution-number',type=int,choices=(1,2),default=1);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    need(re.fullmatch('[0-9a-f]{40}',a.producer_root),'exact_published_producer')
    supplied=[a.admission_controller,a.admission_owned_job,a.admission_producer_root]
    need(all(v is None for v in supplied) or all(v is not None for v in supplied),'explicit_admission_arguments_together')
    if a.admission_controller is not None:
        need(all(p.resolve().is_relative_to(CTL) for p in (a.admission_controller,a.admission_owned_job)) and
            re.fullmatch('[0-9a-f]{40}',a.admission_producer_root),'explicit_published_admission_scope')
    sys.dont_write_bytecode=True;os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    raw=subprocess.check_output([GIT,'-C',str(CACHE),'show',a.producer_root+':Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name],creationflags=0x08000000)
    need(raw==Path(__file__).read_bytes().replace(b'\r\n',b'\n'),'published_controller_required')
    out=a.output.resolve();need(out.is_relative_to(CTL) and not out.exists(),'fresh_controller_required');out.mkdir(parents=True)
    state=dict(kind='axone_p6_post_admission_control_controller',schema_version=1,root_commit=ROOT,
        producer_root=a.producer_root,finished=False,complete=False,phase='waiting_for_closed_25_test_admission',
        main_p6_executed=False,training_performed=False,engineering_controls_executed=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        while not admission_ready(a.admission_controller,a.admission_owned_job,a.admission_producer_root or ADMISSION_PRODUCER):time.sleep(10)
        sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/ROOT[:8]
        prototype=Path(r'C:\Projects\nmsdk-axone-sdks')/PROTOTYPE[:8]
        sys.path[:0]=[str(prototype),str(prototype/'Scripts/StructTrain/AxoneTimeLearner')]
        import bind_main_axone_evaluation as binder
        import generate_main_axone_evaluation_source as generator
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as group
        seal=binder.h.load('post_p6_admission_archive',sdk/binder.SCRIPTS/'Seal-Server15Attempt.py')
        admission=DATA/'Seals/p6-main-admission-3b311fbe-01/pointer.archive.json'
        binder.declaration_admission(prototype,prototype,PROTOTYPE,DATA,admission,seal,generator)
        if a.execution_number==2:prestart_second_execution(DATA)
        control=DATA/'Experiments'/f'native-group-control-3b311fbe-execution-{a.execution_number:02}'
        analysis=DATA/'Experiments/native-group-control-3b311fbe-analysis-01'
        need(not control.exists() and not analysis.exists(),'existing_control_must_not_be_replayed')
        runtime=DATA/'Runtime/3b311fbe-release-01'
        if a.runtime is not None:
            from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
            selected=a.runtime.resolve(strict=True)
            need(selected.is_relative_to(DATA/'Runtime') and selected!=runtime,'separate_runtime_projection_required')
            original=inventory(runtime)
            expected={k:v for k,v in original.items()if not (k.startswith('Lib.CMake/') and k.lower().endswith('.lib'))}
            need(len(expected)<len(original) and inventory(selected)==expected,'exact_runtime_projection_required')
            runtime=selected
        cache=Path(r'C:\Projects\nmsdk-axone-builds\3b311fbe-release-01\CMakeCache.txt')
        args=['--source-root',str(sdk),'--runtime',str(runtime),'--cache',str(cache),
            '--data-root',str(DATA),'--output',str(control),'--root-commit',ROOT,
            '--plan-workspace-path',binder.BASE+'P5/native-group-ten-control-v1/plan.json']
        state['phase']='serial_plus_ten_native_controls';save()
        with OwnedWorker(python=sys.executable,entry=sdk/binder.SCRIPTS/'Run-Server15NativeGroupControl.py',
            arguments=args,output=DATA/'Reviews'/f'p6-control-3b311fbe-native-{a.execution_number:02}',memory_bytes=14*1024**3,
            maximum_processes=64,maximum_wall_seconds=86400) as w:job=w.wait()
        state['native_control_job']=job;save();natural(job)
        verdict=read(control/'result.json')
        need(verdict.get('analysis_complete') is True and verdict.get('native_controls_complete') is True and
            verdict.get('cases_complete')==11,'actual_eleven_controls_required')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA,archive_id=binder.h.ARCHIVE,attempt=control,role='analysis',
                seal_id=control.name,maximum_bytes=16*1024**3,maximum_files=100000))
        execution=DATA/'Seals'/control.name/'pointer.archive.json'
        binder.h.verified_pointer(DATA,execution,seal,False)
        state.update(engineering_controls_executed=True,execution_pointer=str(execution),phase='independent_full_trace_parity');save()
        adapter=sdk/binder.SCRIPTS/'Seal-Server15Attempt.py'
        args=['--data-root',str(DATA),'--execution-pointer',str(execution),'--archive-adapter',str(adapter),
            '--archive-adapter-sha256',binder.h.sha(adapter.read_bytes()),'--output',str(analysis)]
        with OwnedWorker(python=sys.executable,entry=sdk/binder.SCRIPTS/'Analyze-Server15NativeGroupControl.py',
            arguments=args,output=DATA/'Reviews'/f'p6-control-3b311fbe-reader-{a.execution_number:02}',memory_bytes=4*1024**3,
            maximum_processes=16,maximum_wall_seconds=15000) as w:job=w.wait()
        state['independent_reader_job']=job;save();natural(job)
        verdict=read(analysis/'result.json')
        need(verdict.get('analysis_complete') is True and verdict.get('maximum_verified_workers')==10 and
            verdict.get('actual_native_cases')==11 and verdict.get('windows')==99 and
            verdict.get('all_parallel_physical_traces_equal_serial_and_legacy') is True,'real_full_trace_parity_required')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA,archive_id=binder.h.ARCHIVE,attempt=analysis,role='analysis',
                seal_id=analysis.name,maximum_bytes=256*1024**2,maximum_files=10000))
        pointer=DATA/'Seals'/analysis.name/'pointer.archive.json'
        state['group_admission']=group.verify_control(DATA,prototype,PROTOTYPE,seal,pointer)
        state.update(complete=True,phase='real_ten_worker_control_verified_binding_pending',control_pointer=str(pointer))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
