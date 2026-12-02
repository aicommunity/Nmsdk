"""Continue only the closed P7 link failure in a separately bounded Job."""
import argparse
import ast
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
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-link-continuation-v1.json'
BRANCH='work/axone_timelearner/104-p7-link-continuation'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,reason):
    if not value:raise ValueError(reason)


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):return json.loads(Path(path).read_bytes())


def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2);f.write('\n')


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def git(repo,*args,payload=None):
    r=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True,timeout=120)
    need(r.returncode==0,r.stderr.decode(errors='replace')[-2000:]);return r.stdout


def objects(build):
    return {p.relative_to(build).as_posix():{'bytes':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns} for p in build.rglob('*.obj')}


def worker(source):
    cfg=read(source/PROTOCOL);policy=read(source/cfg['original_build_protocol'])
    sdk=Path(cfg['sdk_root']);build=Path(cfg['build_root']);runtime=Path(cfg['runtime_root'])
    evidence=DATA/'Builds'/cfg['evidence_name'];profile=module('link_profile',source/SCRIPTS/'p7_sdk_build_worker.py')
    cleanup=module('link_helpers',source/SCRIPTS/'framed_artifact_probe_worker.py')
    result=dict(kind='axone_P7_link_phase',complete=False,models_executed=False)
    try:
        need(git(sdk,'rev-parse','HEAD').decode().strip()==cfg['sdk_commit'] and not git(sdk,'status','--porcelain','--untracked-files=all'),'link_sdk_changed')
        result['profile_before']=profile.profile(Path(policy['reference_cache']),build/'CMakeCache.txt',sdk,build,runtime,policy)
        before=objects(build);cache_hash=sha(build/'CMakeCache.txt');need(len(before)>100,'link_existing_objects_missing')
        write(Path.cwd()/'objects-before.json',before)
        old=profile.cache(build/'CMakeCache.txt')
        command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(sdk/SCRIPTS/'Build-Server15.ps1'),
            '-Action','build','-VcpkgRoot',policy['vcpkg_root'],'-QtRoot',policy['qt_root'],
            '-CMakeExecutable',old['CMAKE_COMMAND'][1],'-NinjaExecutable',old['CMAKE_MAKE_PROGRAM'][1],
            '-BuildRoot',str(build),'-RuntimeRoot',str(runtime),'-DependencyRoot',policy['existing_dependency_root'],
            '-EvidenceRoot',str(evidence),'-PythonExecutable',sys.executable,'-Jobs','1','-UseExistingDependencies']
        write(Path.cwd()/'command.json',command)
        with Path('build.stdout.log').open('xb') as stdout,Path('build.stderr.log').open('xb') as stderr:
            completed=subprocess.run(command,stdout=stdout,stderr=stderr,timeout=cfg['worker_wall_seconds']-90,creationflags=subprocess.CREATE_NO_WINDOW)
        result['subprocess_returncode']=completed.returncode
        after=objects(build);write(Path.cwd()/'objects-after.json',after)
        result.update(object_count=len(before),objects_unchanged=before==after,cache_unchanged=sha(build/'CMakeCache.txt')==cache_hash)
        need(completed.returncode==0 and before==after and result['cache_unchanged'],'link_failed_or_recompiled_objects')
        outcome=read(evidence/'build-result.json');need(outcome['completed'] and outcome['build_exit']==outcome['deployment_exit']==0,'link_deploy_incomplete')
        need(not git(sdk,'status','--porcelain','--untracked-files=all'),'link_sdk_modified_by_build')
        result['profile_after']=profile.profile(Path(policy['reference_cache']),build/'CMakeCache.txt',sdk,build,runtime,policy)
        result['executables']=[dict(name=n+'.exe',bytes=(runtime/(n+'.exe')).stat().st_size,sha256=sha(runtime/(n+'.exe'))) for n in policy['targets']]
        result['complete']=True
    except Exception:result['error']=traceback.format_exc()
    finally:
        try:result['owned_service_cleanup']=cleanup.close_owned_compiler_helpers(source,memory_bytes=cfg['worker_memory_bytes'],maximum_processes=cfg['worker_maximum_processes'])
        except Exception:result['cleanup_error']=traceback.format_exc();result['complete']=False
    write('phase-result.json',result);return 0 if result['complete'] else 1


def controller(commit,out):
    need(out.parent==CONTROL and re.fullmatch('[a-z0-9-]+',out.name) and not out.exists(),'link_fresh_control')
    out.mkdir();source=out/'source';jobs=[]
    result=dict(kind='axone_P7_private_sdk_full_build',schema_version=3,analysis_complete=False,producer_commit=commit,
        controller_pid=os.getpid(),models_executed=False,native_tests_executed=False,new_training=False,finished=False)
    artifacts=DATA/'Experiments'/out.name;need(not artifacts.exists(),'link_fresh_artifact_namespace');artifacts.mkdir()
    try:
        git(ROOT,'merge-base','--is-ancestor',commit,'origin/'+BRANCH);bin_head=git(ROOT,'ls-tree',commit,'Bin').decode().split()[2]
        own=[SCRIPTS+n for n in ('Continue-Server15P7Link.py','p7_sdk_build_worker.py','framed_artifact_probe_worker.py','windows_owned_worker.py','Seal-Server15Attempt.py')]
        own+=['Docs/StructTrain/AxoneTimeLearner/P7LinkContinuationProtocol-20261202.ru.md']
        names=sorted(set(own+[n for n in git(ROOT,'ls-tree','-r','--name-only',commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py')]))
        protocols=[PROTOCOL,'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-full-sdk-build-v1.json']
        for repo,head,selected in [(ROOT,commit,names),(ROOT/'Bin',bin_head,protocols)]:
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+(n[4:] if repo!=ROOT else n)+'\n' for n in selected).encode());offset=0
            for name in selected:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','link_source_missing:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','link_source_truncated');p=source/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name)
            need(offset==len(raw),'link_source_trailing_bytes')
        need((source/SCRIPTS/'Continue-Server15P7Link.py').read_bytes()==Path(__file__).read_bytes(),'link_unpublished_controller')
        cfg=read(source/PROTOCOL);need(cfg['kind']=='axone_P7_link_continuation_protocol' and cfg['schema_version']==1,'link_protocol')
        sys.path.insert(0,str(source));owned=module('link_owned_worker',source/SCRIPTS/'windows_owned_worker.py')
        profile=module('link_controller_profile',source/SCRIPTS/'p7_sdk_build_worker.py')
        sealer=source/SCRIPTS/'Seal-Server15Attempt.py';common=[sys.executable,'-I','-S','-B',str(sealer),'--data-root',str(DATA),'--archive-id',ARCHIVE]
        for key in ['negative_build_pointer','configure_pointer']:subprocess.run(common+['--verify-pointer',cfg[key]],check=True)
        negative=read(cfg['negative_controller']);need(negative['finished'] is True and negative['analysis_complete'] is False and negative['root_commit']==cfg['sdk_commit'] and
            all(j['all_processes_closed'] for j in negative['service_jobs']),'link_exact_closed_negative_predecessor')
        old_build=read(DATA/read(cfg['negative_build_pointer'])['attempt_relative']/'build-result.json');need(old_build['build_exit']==1 and old_build['deployment_exit'] is None,'link_predecessor_build_failure')
        ps="Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('Test_PulseLib_StorageComponents.exe','NeuroModelerConsole.exe','link.exe','cl.exe','ninja.exe') } | Select-Object ProcessId,Name | ConvertTo-Json -Compress"
        live=subprocess.run(['powershell','-NoProfile','-Command',ps],capture_output=True,check=True,text=True);need(not live.stdout.strip(),'link_live_scientific_or_build_processes')
        need(profile.memory_available()>=cfg['minimum_start_available_memory_bytes'] and shutil.disk_usage('C:\\').free>=cfg['minimum_C_free_bytes'] and
            shutil.disk_usage(DATA).free>=cfg['minimum_E_free_bytes'],'link_resource_start_reserve')
        before={p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file()}
        need(not (DATA/'Builds'/cfg['evidence_name']).exists(),'link_fresh_build_evidence')
        with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'Continue-Server15P7Link.py',arguments=['--worker','--source-root',str(source)],
            output=out/'link-job',memory_bytes=cfg['worker_memory_bytes'],maximum_processes=cfg['worker_maximum_processes'],maximum_wall_seconds=cfg['worker_wall_seconds']) as job:
            write(out/'live-owner.json',dict(controller_pid=os.getpid(),worker_pid=int(job.process.pid),worker_identity=job.identity))
            while True:
                closed=job.poll()
                if closed is not None:break
                need(profile.memory_available()>=cfg['minimum_during_available_memory_bytes'] and shutil.disk_usage('C:\\').free>=cfg['minimum_C_free_bytes'] and
                    shutil.disk_usage(DATA).free>=cfg['minimum_E_free_bytes'],'link_during_resource_reserve');time.sleep(1)
        jobs.append(closed);phase=read(out/'link-job/phase-result.json');result['phase_result']=phase
        need(closed['all_processes_closed'] and closed['execution']=='completed' and closed['validity']=='valid' and closed['returncode']==0 and phase['complete'],'link_job_not_accepted')
        need(before=={p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file()},'link_source_changed')
        result.update(analysis_complete=True,root_commit=cfg['sdk_commit'],bin_commit=bin_head,build_root=cfg['build_root'],runtime_root=cfg['runtime_root'])
    except Exception:result['error']=traceback.format_exc()
    result.update(finished=True,service_jobs=jobs);write(out/'result.json',result);write(artifacts/'result.json',result)
    if source.exists():shutil.copytree(source,artifacts/'producer')
    if (out/'link-job').exists():shutil.copytree(out/'link-job',artifacts/'service-job')
    if (out/'live-owner.json').exists():shutil.copy2(out/'live-owner.json',artifacts/'live-owner.json')
    print(json.dumps({k:result.get(k) for k in ['analysis_complete','error']}),flush=True)
    return 0 if result['analysis_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit');p.add_argument('--output',type=Path);p.add_argument('--worker',action='store_true');p.add_argument('--source-root',type=Path)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','link_server15_required');sys.dont_write_bytecode=True
    if a.worker:return worker(a.source_root.resolve(strict=True))
    need(a.root_commit and re.fullmatch('[0-9a-f]{40}',a.root_commit) and a.output,'link_controller_arguments')
    return controller(a.root_commit,a.output.resolve())


if __name__=='__main__':raise SystemExit(main())
