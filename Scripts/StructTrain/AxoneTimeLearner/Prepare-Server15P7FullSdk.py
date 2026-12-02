"""Build a private complete P7 SDK while leaving all live runtimes frozen."""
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
BRANCH='work/axone_timelearner/102-p7-full-sdk-build'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-full-sdk-build-v1.json'


def need(value,reason):
    if not value:raise ValueError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2500:]);return p.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def write(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'P7_full_sdk_server15')
    out=a.output.resolve();need(out.parent==CONTROL and re.fullmatch('[a-z0-9-]+',out.name) and not out.exists(),'P7_full_sdk_fresh_control')
    marker=json.loads((DATA/'archive.root.json').read_bytes())
    need(marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017','P7_full_sdk_archive_identity')
    out.mkdir();jobs=[];phases=[];seals=[]
    result={'kind':'axone_P7_private_sdk_full_build','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'controller_pid':os.getpid(),'models_executed':False,'native_tests_executed':False,'new_training':False,
        'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        source=out/'source';names={SCRIPTS+n for n in ('p7_sdk_build_worker.py','Prepare-Server15P7FullSdk.py',
            'Initialize-Server15-reference-v4.ps1','Build-Server15.ps1','windows_owned_worker.py',
            'framed_artifact_probe_worker.py','Seal-Server15Attempt.py')}
        names.update(n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        names.add(PROTOCOL);records=[]
        for repo,head,selected in ((ROOT,a.root_commit,sorted(n for n in names if not n.startswith('Bin/'))),(ROOT/'Bin',modules['Bin'],[PROTOCOL])):
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+(n[4:] if repo!=ROOT else n)+'\n' for n in selected).encode());offset=0
            for name in selected:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','P7_full_sdk_blob:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','P7_full_sdk_blob_truncated')
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name)
                records.append({'workspace_path':name,'repository_commit':head,'bytes':size,'sha256':sha(payload)})
            need(offset==len(raw),'P7_full_sdk_source_trailing')
        need((source/SCRIPTS/'Prepare-Server15P7FullSdk.py').read_bytes()==Path(__file__).read_bytes(),'P7_full_sdk_unpublished_controller')
        protocol=json.loads((source/PROTOCOL).read_bytes())
        need(protocol['kind']=='axone_P7_private_full_sdk_build_protocol' and protocol['model_execution_allowed'] is False and
            protocol['scientific_execution_allowed'] is False and protocol['compile_jobs']==1 and
            protocol['targets']==['NeuroModelerConsole','Test_PulseLib_StorageComponents'] and
            protocol['worker_memory_bytes']==2*1024**3 and protocol['worker_maximum_processes']==64,'P7_full_sdk_protocol_scope')
        ref_sdk=Path(protocol['reference_source_root']);reference_cache=Path(protocol['reference_cache'])
        need(git(ref_sdk,'rev-parse','HEAD').decode().strip()==protocol['reference_source_commit'] and
            not git(ref_sdk,'status','--porcelain','--untracked-files=no'),'P7_full_sdk_reference_source_changed')
        reference_hash=sha(reference_cache.read_bytes());shutil.copy2(reference_cache,out/'reference-CMakeCache.txt')
        short=a.root_commit[:8];sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/short;build=Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-release-01')
        runtime=DATA/'Runtime'/(short+'-release-01');setup=DATA/'Setup'/('prepare-'+short+'-01')
        configure=DATA/'Builds'/('configure-'+short+'-01');built=DATA/'Builds'/('build-'+short+'-01');artifacts=DATA/'Reviews'/out.name
        need(all(not p.exists() for p in (sdk,build,runtime,setup,configure,built,artifacts)),'P7_full_sdk_fresh_output_namespaces')
        need(shutil.disk_usage('C:\\').free>protocol['minimum_C_free_bytes'] and shutil.disk_usage(DATA).free>protocol['minimum_E_free_bytes'],'P7_full_sdk_disk_reserve')
        artifacts.mkdir(parents=True);write(out/'source-files.json',records)
        before={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        sys.path.insert(0,str(source));owned=load('P7_full_sdk_owned',source/SCRIPTS/'windows_owned_worker.py')
        worker=load('P7_full_sdk_memory',source/SCRIPTS/'p7_sdk_build_worker.py')
        result.update(source_sdk=str(sdk),build_root=str(build),runtime_root=str(runtime),setup_evidence=str(setup),
            configure_evidence=str(configure),build_evidence=str(built),artifacts_directory=str(artifacts),module_commits=modules)
        for action in ('setup','configure','build'):
            need(worker.memory_available()>=protocol['minimum_start_available_memory_bytes'],'P7_full_sdk_start_memory_reserve')
            with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'p7_sdk_build_worker.py',arguments=[
                '--action',action,'--source-root',str(source),'--sdk-root',str(sdk),'--build-root',str(build),'--runtime-root',str(runtime),
                '--setup-evidence',str(setup),'--configure-evidence',str(configure),'--build-evidence',str(built),
                '--artifact-root',str(artifacts),'--root-commit',a.root_commit],output=out/(action+'-job'),
                memory_bytes=protocol['worker_memory_bytes'],maximum_processes=protocol['worker_maximum_processes'],
                maximum_wall_seconds=protocol['worker_wall_seconds'][action]) as job:
                progress={'phase':action,'controller_pid':os.getpid(),'worker_pid':int(job.process.pid),'worker_identity':job.identity,
                    'root_commit':a.root_commit,'models_executed':False,'finished':False}
                write(out/'progress.json',progress);print(json.dumps(progress),flush=True)
                last=0.
                while True:
                    closed=job.poll()
                    if closed is not None:break
                    if time.monotonic()-last>=5:
                        last=time.monotonic();free_memory=worker.memory_available()
                        free_C=shutil.disk_usage('C:\\').free;free_E=shutil.disk_usage(DATA).free
                        progress.update(free_memory=free_memory,free_C=free_C,free_E=free_E);write(out/'progress.json',progress)
                        need(free_memory>=protocol['minimum_during_available_memory_bytes'] and
                            free_C>=protocol['minimum_C_free_bytes'] and free_E>=protocol['minimum_E_free_bytes'],'P7_full_sdk_during_resource_reserve')
                    time.sleep(.25)
            jobs.append(closed);phase_path=out/(action+'-job/phase-result.json')
            if phase_path.exists():phases.append(json.loads(phase_path.read_bytes()))
            # Keep completed setup/configuration/build evidence even after failure.
            evidence,role=(setup,'setup') if action=='setup' else (configure,'build') if action=='configure' else (built,'build')
            terminal=evidence/('initialization.json' if role=='setup' else 'build-result.json')
            if terminal.exists():
                seal_id=evidence.name;adapter=source/SCRIPTS/'Seal-Server15Attempt.py'
                common=['--data-root',str(DATA),'--archive-id',marker['archive_id']]
                for args in (['--attempt',str(evidence),'--role',role,'--seal-id',seal_id],['--verify-pointer',str(DATA/'Seals'/seal_id/'pointer.archive.json')]):
                    subprocess.run([sys.executable,'-I','-S','-B',str(adapter),*common,*args],check=True)
                seals.append({'seal_id':seal_id,'role':role,'pointer':str(DATA/'Seals'/seal_id/'pointer.archive.json')})
            need(closed['all_processes_closed'] is True and closed['execution']=='completed' and closed['validity']=='valid' and
                closed['returncode']==0 and phase_path.exists() and phases[-1]['complete'] is True,'P7_full_sdk_phase_failed:'+action)
        need(before=={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()},'P7_full_sdk_staged_source_changed')
        need(sha(reference_cache.read_bytes())==reference_hash and not git(ref_sdk,'status','--porcelain','--untracked-files=no'),'P7_full_sdk_reference_changed')
        need(git(sdk,'rev-parse','HEAD').decode().strip()==a.root_commit and not git(sdk,'status','--porcelain','--untracked-files=no'),'P7_full_sdk_built_source_changed')
        result.update(analysis_complete=True,full_build_complete=True,cache_profile_equal=True,reference_cache_sha256=reference_hash)
    except Exception:result['error']=traceback.format_exc()
    result.update(service_jobs=jobs,service_phases=phases,evidence_seals=seals,finished=True)
    write(out/'result.json',result)
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','full_build_complete','error')}),flush=True)
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
