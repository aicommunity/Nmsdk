"""Verify already-built artifacts after the console-helper wait error, then run all 25 tests."""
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
import traceback
from types import SimpleNamespace

CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ROOT='3b311fbefe3e79be936a25271cb6a2340bc5e0f7'
BUILDER='6e007140ef20ebb5080880b306578474186938f0'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(v,reason):
    if not v:raise RuntimeError('compiled_p6_admission_'+reason)


def read(path):return json.loads(Path(path).read_bytes())


def build_metadata(stage,controller,job,result,attempt):
    need(stage.get('root_commit')==ROOT and stage.get('stage')=='Build' and stage.get('finished') is True and
        stage.get('complete') is True and stage.get('full_sdk_compiled') is True and not stage.get('error'),
        'completed_build_output_required')
    need(controller.get('kind')=='axone_prepared_p6_build_controller' and controller.get('root_commit')==ROOT and
        controller.get('producer_root')==BUILDER and controller.get('finished') is True and controller.get('complete') is False and
        type(controller.get('build_returncode')) is int and controller['build_returncode']==0 and
        controller.get('phase')=='waiting_for_owned_build_helpers' and
        controller.get('error','').endswith('RuntimeError: p6_prepared_build_build_helpers_not_closed\n') and
        controller.get('models_executed') is False,'finite_post_compile_wait_failure_required')
    need(job.get('execution')=='process_error' and job.get('validity')=='valid' and type(job.get('returncode')) is int and
        job['returncode']==1 and job.get('all_processes_closed') is True and job.get('descendants_terminated') is False and
        job.get('job_name')==r'Local\AxoneWorker-1b0e0a12-5a31-4b37-8198-f8b9716ea6af',
        'closed_original_owner_required')
    need(result.get('kind')=='axone_server15_build_result' and result.get('completed') is True and not result.get('error') and
        all(type(result.get(k)) is int and result[k]==0 for k in ('configure_exit','build_exit','deployment_exit')) and
        len(result.get('preflight_exits',[]))==3 and
        all(type(r.get('exit_code')) is int and r['exit_code']==0 for r in result['preflight_exits']),
        'all_real_build_commands_must_succeed')
    need(attempt.get('root_commit')==ROOT and attempt.get('computer')=='AQUA3060' and attempt.get('action')=='all' and
        attempt.get('vc_tools_version')=='14.40.33807' and attempt.get('vcpkg_commit')=='5cad485d1ddb649c8fa1022bf0b3908555e6e6ba' and
        attempt.get('source_root')==r'C:\Projects\nmsdk-axone-sdks\3b311fbe' and
        attempt.get('scientific_execution') is False and attempt.get('tests_executed') is False,'exact_build_profile_required')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--producer-root',required=True);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    need(re.fullmatch('[0-9a-f]{40}',a.producer_root),'exact_producer_required')
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','');sys.dont_write_bytecode=True
    raw=subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
        a.producer_root+':Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name],creationflags=0x08000000)
    need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==raw,'published_source_required')
    out=a.output.resolve();need(out.is_relative_to(CTL) and not out.exists(),'fresh_output_required');out.mkdir(parents=True)
    state=dict(kind='axone_p6_after_build_admission_controller',schema_version=1,root_commit=ROOT,producer_root=a.producer_root,
        finished=False,complete=False,phase='read_existing_compiled_artifacts',main_p6_executed=False,training_performed=False,
        original_build_controller_promoted=False,build_repeated=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        sdk=Path(r'C:\Projects\nmsdk-axone-sdks\3b311fbe');sys.path.insert(0,str(sdk))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import record
        from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_lineage as h
        build=DATA/'Builds/build-3b311fbe-01';stage=CTL/'p6-retained-build-3b311fbe-01'
        paths=[stage/'state.json',CTL/'p6-prepared-build-196-01/controller/result.json',
            CTL/'p6-prepared-build-196-01/owned-worker.json',build/'build-result.json',build/'build-attempt.json']
        build_metadata(*[read(path)for path in paths])
        before=read(stage/'source-before.json');after=read(stage/'source-after.json')
        need(before==after and before['source_closure']==source_closure(sdk),'source_closure_changed')
        paths += [stage/'source-before.json',stage/'source-after.json']
        evidence=[dict(path=str(path),**record(path))for path in paths]
        state['compiled_artifact_evidence']=evidence;save()
        attempt=DATA/'NativeChecks/p6-main-admission-3b311fbe-01'
        need(not attempt.exists(),'existing_native_must_not_be_replayed')
        protocol=sdk/h.BASE/'protocols/P6-main-axone-evaluation-admission-v5.json'
        args=['--source-root',str(sdk),'--runtime',str(DATA/'Runtime/3b311fbe-release-01'),
            '--cache',r'C:\Projects\nmsdk-axone-builds\3b311fbe-release-01\CMakeCache.txt',
            '--protocol',str(protocol),'--data-root',str(DATA),'--output',str(attempt),
            '--archive-id',h.ARCHIVE,'--expected-root-commit',ROOT,'--wall-seconds','1800','--memory-bytes',str(2*1024**3)]
        state['phase']='native_25_admission';save()
        with OwnedWorker(python=sys.executable,entry=sdk/h.SCRIPTS/'Run-Server15NativeGate.py',arguments=args,
            output=DATA/'Reviews/p6-main-admission-3b311fbe-compiled-201-01',memory_bytes=3*1024**3,
            maximum_processes=16,maximum_wall_seconds=2100) as w:job=w.wait()
        state['gate_owned_job']=job;save()
        need(job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'],'actual_native_failed_no_retry')
        result=read(attempt/'result.json')
        need(result.get('complete') is True and result.get('native_checks_passed') is True and result.get('expected_cases')==25,
            'actual_full_25_admission_required')
        need(evidence==[dict(path=str(path),**record(path))for path in paths],'original_build_evidence_changed')
        seal=h.load('compiled_p6_admission_archive',sdk/h.SCRIPTS/'Seal-Server15Attempt.py')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA,archive_id=h.ARCHIVE,attempt=attempt,role='native',seal_id=attempt.name,
                maximum_bytes=256*1024**2,maximum_files=1000))
        pointer=DATA/'Seals'/attempt.name/'pointer.archive.json';sealed=h.verified_pointer(DATA,pointer,seal,True)
        state.update(complete=True,phase='25_cpp_admission_complete_main_p6_pending',native_checks_passed=25,
            pointer=str(pointer),manifest_sha256=sealed['manifest']['sha256'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
