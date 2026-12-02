"""Wait for the declared memory, then build the already accepted private SDK."""
import argparse
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
CONFIG='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-full-sdk-resume-v1.json'


def need(value,reason):
    if not value:raise ValueError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def git(repo,*args):return subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True,check=True).stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def write(path,value):
    temporary=path.with_suffix(path.suffix+'.tmp');temporary.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8');os.replace(temporary,path)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.producer_commit),'P7_resume_server15')
    out=a.output.resolve();need(out.parent==CONTROL and not out.exists() and re.fullmatch('[a-z0-9-]+',out.name),'P7_resume_fresh_control')
    bin_head=git(ROOT,'ls-tree',a.producer_commit,'Bin').decode().split()[2]
    raw_config=git(ROOT/'Bin','show',bin_head+':'+CONFIG[4:]);config=json.loads(raw_config)
    need(config['kind']=='axone_P7_prepared_sdk_build_resume' and config['rerun_setup'] is False and
        config['model_execution_allowed'] is config['scientific_execution_allowed'] is False,'P7_resume_configuration')
    expected=git(ROOT,'show',a.producer_commit+':'+SCRIPTS+'Resume-Server15P7FullSdk.py')
    need(expected==Path(__file__).read_bytes(),'P7_resume_unpublished_producer')
    sdk=Path(config['prepared_source_root']);commit=config['prepared_source_commit']
    need(sdk.parent==Path(r'C:\Projects\nmsdk-axone-sdks') and git(sdk,'rev-parse','HEAD').decode().strip()==commit and
        not git(sdk,'status','--porcelain','--untracked-files=all'),'P7_resume_prepared_sdk_changed')
    seal=load('P7_resume_sealer',sdk/(SCRIPTS+'Seal-Server15Attempt.py'))
    def verified(relative,manifest_hash):
        value=Path(relative);need(not value.is_absolute() and not value.drive and '..' not in value.parts,'P7_resume_pointer_path')
        path=seal.private(DATA/value);need(path.is_relative_to(DATA),'P7_resume_pointer_escape')
        seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=path,
            maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=json.loads(path.read_bytes());need(pointer['manifest']['sha256']==manifest_hash,'P7_resume_parent_hash');return pointer
    previous=verified(config['predecessor_pointer'],config['predecessor_manifest_sha256'])
    setup_pointer=verified(config['setup_pointer'],config['setup_manifest_sha256'])
    parent=seal.private(DATA/previous['attempt_relative']);prior=json.loads((parent/'result.json').read_bytes())
    need(prior['finished'] is True and prior['analysis_complete'] is False and prior['root_commit']==commit and
        'P7_full_sdk_start_memory_reserve' in prior['error'] and len(prior['service_jobs'])==1 and
                prior['service_jobs'][0]['all_processes_closed'] is True and prior['service_jobs'][0]['returncode']==0 and
        prior['service_jobs'][0]['execution']=='completed' and prior['service_jobs'][0]['validity']=='valid' and
        len(prior['service_phases'])==1 and prior['service_phases'][0]['complete'] is True,'P7_resume_only_completed_setup')
    out.mkdir();source=out/'source';shutil.copytree(parent/'source',source)
    (out/'controller-producer.py').write_bytes(expected);(out/'resume-protocol.json').write_bytes(raw_config)
    for name in ('p7_sdk_build_worker.py','Build-Server15.ps1','framed_artifact_probe_worker.py','windows_owned_worker.py'):
        need((source/SCRIPTS/name).read_bytes()==git(ROOT,'show',a.producer_commit+':'+SCRIPTS+name),'P7_resume_worker_or_build_code_changed:'+name)
    policy=json.loads((source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-full-sdk-build-v1.json').read_bytes())
    sys.path[:0]=[str(source),str(source/SCRIPTS)]
    owned=load('P7_resume_owned',source/(SCRIPTS+'windows_owned_worker.py'));worker=load('P7_resume_worker',source/(SCRIPTS+'p7_sdk_build_worker.py'))
    current=C.WinDLL('kernel32').GetCurrentProcess;current.restype=C.c_void_p
    identity=owned._Windows().identity(current())
    short=commit[:8];build=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-'+config['output_suffix']);runtime=DATA/'Runtime'/(short+'-'+config['output_suffix'])
    configure=DATA/'Builds'/('configure-'+short+'-resume-01');built=DATA/'Builds'/('build-'+short+'-resume-01');artifacts=DATA/'Reviews'/out.name
    need(all(not p.exists() for p in (build,runtime,configure,built,artifacts)),'P7_resume_fresh_output_namespaces')
    # Reserve unique output directories before a possibly long memory wait.
    build.mkdir(parents=True);runtime.mkdir(parents=True);artifacts.mkdir(parents=True)
    jobs=[];phases=[];seals=[]
    result={'kind':'axone_P7_private_sdk_full_build','schema_version':2,'analysis_complete':False,'root_commit':commit,
        'producer_commit':a.producer_commit,'controller_pid':os.getpid(),'controller_identity':identity,
        'source_sdk':str(sdk),'build_root':str(build),'runtime_root':str(runtime),'artifacts_directory':str(artifacts),
        'setup_reused':True,'models_executed':False,'native_tests_executed':False,'new_training':False,'finished':False}
    progress={**result,'phase':'waiting_for_memory'};write(out/'progress.json',progress);print(json.dumps(progress),flush=True)
    try:
        setup=DATA/setup_pointer['attempt_relative'];deadline=time.monotonic()+config['maximum_memory_wait_seconds']
        for action in ('configure','build'):
            required=policy['minimum_start_available_memory_bytes']+config['bootstrap_memory_slack_bytes']
            while True:
                available=worker.memory_available()
                need(shutil.disk_usage('C:\\').free>=policy['minimum_C_free_bytes'] and shutil.disk_usage(DATA).free>=policy['minimum_E_free_bytes'],'P7_resume_disk_reserve')
                if available>=required:break
                need(time.monotonic()<deadline,'P7_resume_memory_wait_deadline')
                progress.update(phase='waiting_for_memory_before_'+action,available_memory=available,required_memory=required)
                write(out/'progress.json',progress);time.sleep(2)
            need(git(sdk,'rev-parse','HEAD').decode().strip()==commit and not git(sdk,'status','--porcelain','--untracked-files=all'),'P7_resume_sdk_changed_while_waiting')
            with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'p7_sdk_build_worker.py',arguments=[
                '--action',action,'--source-root',str(source),'--sdk-root',str(sdk),'--build-root',str(build),'--runtime-root',str(runtime),
                '--setup-evidence',str(setup),'--configure-evidence',str(configure),'--build-evidence',str(built),
                '--artifact-root',str(artifacts),'--root-commit',commit],output=out/(action+'-job'),memory_bytes=policy['worker_memory_bytes'],
                maximum_processes=policy['worker_maximum_processes'],maximum_wall_seconds=policy['worker_wall_seconds'][action]) as job:
                progress.update(phase=action,worker_pid=int(job.process.pid),worker_identity=job.identity);write(out/'progress.json',progress);print(json.dumps(progress),flush=True)
                while True:
                    closed=job.poll()
                    if closed is not None:break
                    need(worker.memory_available()>=policy['minimum_during_available_memory_bytes'] and
                        shutil.disk_usage('C:\\').free>=policy['minimum_C_free_bytes'] and shutil.disk_usage(DATA).free>=policy['minimum_E_free_bytes'], 'P7_resume_during_resource_reserve')
                    time.sleep(2)
            jobs.append(closed);phase_path=out/(action+'-job/phase-result.json')
            if phase_path.exists():phases.append(json.loads(phase_path.read_bytes()))
            evidence=configure if action=='configure' else built
            if (evidence/'build-result.json').exists():
                adapter=source/SCRIPTS/'Seal-Server15Attempt.py';common=['--data-root',str(DATA),'--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154']
                for args in (['--attempt',str(evidence),'--role','build','--seal-id',evidence.name],['--verify-pointer',str(DATA/'Seals'/evidence.name/'pointer.archive.json')]):
                    subprocess.run([sys.executable,'-I','-S','-B',str(adapter),*common,*args],check=True)
                seals.append(evidence.name)
            need(closed['all_processes_closed'] is True and closed['execution']=='completed' and closed['validity']=='valid' and closed['returncode']==0 and
                phases and phases[-1]['complete'] is True,'P7_resume_build_phase_failed:'+action)
        need(git(sdk,'rev-parse','HEAD').decode().strip()==commit and not git(sdk,'status','--porcelain','--untracked-files=no'),'P7_resume_built_sdk_changed')
        result.update(analysis_complete=True,full_build_complete=True)
    except Exception:result['error']=traceback.format_exc()
    result.update(finished=True,service_jobs=jobs,service_phases=phases,evidence_seals=seals)
    write(out/'result.json',result);write(out/'progress.json',{**result,'phase':'terminal'})
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','full_build_complete','error')}),flush=True)
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
