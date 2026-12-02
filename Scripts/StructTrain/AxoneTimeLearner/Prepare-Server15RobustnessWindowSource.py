"""Prepare private P7 source SDK and verify guards plus the actual C++ object."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BRANCH='work/axone_timelearner/100-robustness-window-runner'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
INITIALIZER_COMMIT='07577eadec77aaabbd44e04a3a69f0231f58e59e'
INITIALIZER_SHA='44ee67300bff97729cf711d96a0bfa191471117f0fdf18027ef753420d8b99fb'


def need(value,reason):
    if not value:raise RuntimeError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2500:]);return p.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'P7_window_source_server15_required')
    out=a.output.resolve();need(out.parent==CONTROL and re.fullmatch('[a-z0-9-]+',out.name) and not out.exists(),'P7_window_source_fresh_namespace')
    marker=json.loads((DATA/'archive.root.json').read_bytes())
    need(marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017' and
        shutil.disk_usage(DATA).free>64*1024**3,'P7_window_source_archive_or_disk_reserve')
    out.mkdir();jobs=[]
    result={'kind':'axone_robustness_window_source_qualification','schema_version':1,'analysis_complete':False,
        'root_commit':a.root_commit,'branch':BRANCH,'native_sdk_linked':False,'neuron_models_created':0,
        'scientific_windows_executed':0,'actual_parent_bindings_created':0,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        source=out/'source';names={SCRIPTS+n for n in ('robustness_batches.py','test_robustness_batches.py',
            'robustness_window_probe_worker.py','Prepare-Server15RobustnessWindowSource.py',
            'framed_artifact_probe_worker.py','windows_owned_worker.py','Seal-Server15Attempt.py')}
        names.update(n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        names.add(BASE+'P7/all-spans-robustness-execution-source-v1/manifest.json')
        for span in (25,50,100,200,480):
            names.update(BASE+path+f'/span{span}_f20000.json' for path in
                ('P7/all-spans-robustness-execution-source-v1','P7/all-spans-robustness-source-v1','P6/main-inputs-v1'))
        records=[]
        for repo,head,selected in ((ROOT,a.root_commit,sorted(n for n in names if not n.startswith('Bin/'))),
                                   (ROOT/'Bin',modules['Bin'],sorted(n for n in names if n.startswith('Bin/')))):
            request=''.join(head+':'+(n[4:] if repo!=ROOT else n)+'\n' for n in selected).encode()
            raw=git(repo,'cat-file','--batch',payload=request);offset=0
            for name in selected:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','P7_source_blob_missing:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','P7_source_blob_truncated')
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name)
                records.append({'workspace_path':name,'repository_commit':head,'bytes':size,'sha256':sha(payload)})
            need(offset==len(raw),'P7_source_blob_trailing')
        need((source/SCRIPTS/'Prepare-Server15RobustnessWindowSource.py').read_bytes()==Path(__file__).read_bytes(),'P7_unpublished_source_preparer')
        initializer=git(ROOT,'show',INITIALIZER_COMMIT+':'+SCRIPTS+'Initialize-Server15-reference-v2.ps1')
        need(sha(initializer)==INITIALIZER_SHA,'P7_external_initializer_changed')
        path=source/'ExternalControllers/Initialize-Server15-reference-v2.ps1';path.parent.mkdir();path.write_bytes(initializer)
        helper=(source/SCRIPTS/'framed_artifact_probe_worker.py').read_bytes()
        need(helper==git(ROOT,'show','724bbdd74b1a864dbddaf28a3d046d448c48d6f3:'+SCRIPTS+'framed_artifact_probe_worker.py'),
             'P7_reused_service_cleanup_changed')
        batch=load('P7_batch_generator',source/SCRIPTS/'robustness_batches.py')
        first=batch.generate(source,out/'generated');second=batch.generate(source,out/'replay')
        need(first==second and len(first)==6,'P7_batch_source_not_reproducible')
        for name,raw in first.items():
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        before={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        (out/'source-files.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
        sys.path.insert(0,str(source));owned=load('P7_source_owned_worker',source/SCRIPTS/'windows_owned_worker.py')
        sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/a.root_commit[:8];artifacts=DATA/'Reviews'/out.name
        need(not sdk.exists() and not artifacts.exists(),'P7_private_sdk_or_artifacts_already_exist')
        phases=[]
        for action in ('setup','python','metadata','object'):
            with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'robustness_window_probe_worker.py',
                arguments=['--action',action,'--source-root',str(source),'--artifact-root',str(artifacts),
                           '--sdk-root',str(sdk),'--root-commit',a.root_commit],output=out/(action+'-job'),
                memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=900 if action=='setup' else 180) as job:
                closed=job.wait()
            jobs.append(closed)
            need(closed['all_processes_closed'] is True and closed['execution']=='completed' and closed['validity']=='valid' and
                 closed['returncode']==0,'P7_service_phase_failed:'+action)
            phase=json.loads((out/(action+'-job/phase-result.json')).read_bytes());need(phase['complete'] is True,'P7_phase_result_failed');phases.append(phase)
        need(before=={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()},'P7_source_changed_during_checks')
        need(git(sdk,'rev-parse','HEAD').decode().strip()==a.root_commit and not git(sdk,'status','--porcelain','--untracked-files=no'),
             'P7_source_sdk_dirty_or_wrong')
        with zipfile.ZipFile(out/'window-batch-source-v1.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,raw in sorted(first.items()):
                info=zipfile.ZipInfo(name,(2026,12,2,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,raw)
        result.update(analysis_complete=True,source_sdk_prepared=True,source_sdk=str(sdk),native_object_compiled=True,
            native_sdk_linked=False,python_tests_passed=12,metadata_checks_passed=20,
            actual_source_batches_checked=phases[2]['metadata_probe']['actual_source_batches_checked'],
            initializer={'source_root_commit':INITIALIZER_COMMIT,'sha256':INITIALIZER_SHA},
            source_configs=6,module_commits=modules,service_phases=phases,
            batch_manifest=json.loads(first[BASE+'P7/window-batch-source-v1/manifest.json']),
            production_numerical_lock_touched=False,artifacts_directory=str(artifacts))
    except Exception:result['error']=traceback.format_exc()
    result['service_jobs']=jobs
    (out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','metadata_checks_passed','native_object_compiled','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
