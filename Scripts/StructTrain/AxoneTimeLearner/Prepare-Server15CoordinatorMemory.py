"""Qualify real Windows coordinator memory without running neuron models."""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P4-coordinator-memory-v1.json'
BRANCH='work/axone_timelearner/117-main-memory-source'
SCIENTIFIC_BASE='696fc1a72bd6e5be97ed305c82c7c4689e32df1d'
FIX_SOURCE='97a8e5284c2bfed73a81374515d26e86020b7a58'


def need(value,reason):
    if not value:raise ValueError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
        input=payload,capture_output=True,timeout=120)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2000:]);return p.stdout


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'memory_qualification_server15')
    out=a.output.resolve();need(out.parent==CONTROL and re.fullmatch('[a-z0-9-]+',out.name) and not out.exists(),'memory_qualification_fresh_control')
    out.mkdir();source=out/'source';artifacts=DATA/'Reviews'/out.name
    need(not artifacts.exists(),'memory_qualification_fresh_artifacts');artifacts.mkdir()
    temporary=artifacts/'tmp';temporary.mkdir();os.environ.update(TEMP=str(temporary),TMP=str(temporary))
    result=dict(kind='axone_coordinator_memory_qualification',schema_version=1,root_commit=a.root_commit,
        analysis_complete=False,models_executed=False,new_training=False,closed_attempts_mutated=False)
    jobs=[];observations={}
    try:
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        delta=git(ROOT,'diff','--name-only',SCIENTIFIC_BASE,a.root_commit).decode().splitlines()
        allowed={SCRIPTS+n for n in ('windows_group_coordinator.py','test_windows_group_coordinator.py',
            'coordinator_memory_probe.py','Prepare-Server15CoordinatorMemory.py','Seal-Server15Attempt.py')}
        allowed.update(('Bin','Docs/StructTrain/AxoneTimeLearner/P4CoordinatorMemoryProtocol-20261202.ru.md'))
        need(set(delta)<=allowed and not git(ROOT,'diff','--name-only',SCIENTIFIC_BASE,a.root_commit,
             '--','*.cpp','*.h','*.inc','CMakeLists.txt','*/CMakeLists.txt').strip(), 'P4_memory_scientific_code_changed')
        for module_name in ('Libraries/Nmsdk-PulseLib','Rdk'):
            need(git(ROOT,'ls-tree',SCIENTIFIC_BASE,module_name)==git(ROOT,'ls-tree',a.root_commit,module_name),
                 'P4_memory_library_gitlink_changed')
        for name in ('windows_group_coordinator.py','test_windows_group_coordinator.py','coordinator_memory_probe.py'):
            need(git(ROOT,'show',a.root_commit+':'+SCRIPTS+name)==git(ROOT,'show',FIX_SOURCE+':'+SCRIPTS+name),
                 'P4_memory_accepted_fix_changed:'+name)
        bin_head=git(ROOT,'ls-tree',a.root_commit,'Bin').decode().split()[2]
        old_bin=git(ROOT,'ls-tree',SCIENTIFIC_BASE,'Bin').decode().split()[2]
        bin_delta=git(ROOT/'Bin','diff','--name-only',old_bin,bin_head).decode().splitlines()
        need(bin_delta==[PROTOCOL[4:]],'P4_memory_conditions_or_corpora_changed')
        source_recipe=json.loads(git(ROOT/'Bin','show',bin_head+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P4-main-axone-training-source-v1.json'))
        need(len(source_recipe['expected_test_ids'])==260,'P4_memory_full_260_scope')
        result.update(scientific_base_root=SCIENTIFIC_BASE,accepted_fix_source=FIX_SOURCE,
            cpp_and_cmake_bytewise_unchanged=True,production_library_gitlinks_unchanged=True,
            all_260_conditions_and_corpora_bytewise_unchanged=True,root_delta_paths=delta,bin_delta_paths=bin_delta,
            actual_P4_native_and_binding_admission_still_required=True)
        names={SCRIPTS+n for n in ('windows_group_coordinator.py','windows_group_reservation.py','windows_group_probe.py',
            'windows_owned_worker.py','windows_worker_probe.py','test_windows_group_coordinator.py','test_ten_worker_group.py',
            'group_resource_plan.py','test_group_resource_plan.py','coordinator_memory_probe.py',
            'Prepare-Server15CoordinatorMemory.py','Seal-Server15Attempt.py')}
        names.update(n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        records=[]
        for repo,head,selected in [(ROOT,a.root_commit,sorted(names)),(ROOT/'Bin',bin_head,[PROTOCOL])]:
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+(n[4:] if repo!=ROOT else n)+'\n' for n in selected).encode());offset=0
            for name in selected:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','memory_source_missing:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','memory_source_truncated')
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name)
                records.append(dict(workspace_path=name,repository_commit=head,bytes=size,sha256=sha(payload)))
            need(offset==len(raw),'memory_source_trailing_bytes')
        need((source/SCRIPTS/'Prepare-Server15CoordinatorMemory.py').read_bytes()==Path(__file__).read_bytes(),'memory_unpublished_producer')
        cfg=json.loads((source/PROTOCOL).read_bytes());need(cfg['kind']=='axone_coordinator_memory_qualification_protocol' and cfg['schema_version']==1,'memory_protocol')
        need(cfg['legacy_root']==SCIENTIFIC_BASE and cfg['production_coordinator_memory_bytes_unchanged']==512*1024**2,
             'P4_memory_protocol_or_limit_changed')
        legacy=source/'legacy/windows_group_coordinator.py';legacy.parent.mkdir()
        legacy.write_bytes(git(ROOT,'show',cfg['legacy_root']+':'+SCRIPTS+'windows_group_coordinator.py'))
        before={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        (artifacts/'source-inventory.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
        sys.path.insert(0,str(source));owned=module('memory_owned_worker',source/SCRIPTS/'windows_owned_worker.py')
        seal=module('memory_sealer',source/SCRIPTS/'Seal-Server15Attempt.py');seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
        for mode in ('legacy','fixed','group','tests'):
            with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'coordinator_memory_probe.py',
                arguments=['--mode',mode,'--protocol',str(source/PROTOCOL),'--legacy',str(legacy)],
                output=artifacts/(mode+'-job'),**cfg['probe_profile']) as job:
                closed=job.wait()
            jobs.append(closed);record_path=artifacts/(mode+'-job/probe-result.json')
            if record_path.exists():observations[mode]=json.loads(record_path.read_bytes())
            need(closed['all_processes_closed'] is True and closed['execution']=='completed' and closed['validity']=='valid' and
                closed['returncode']==0 and observations.get(mode,{}).get('accepted') is True,'memory_probe_failed:'+mode)
        need(before=={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()},'memory_source_changed')
        result.update(analysis_complete=True,bin_commit=bin_head,legacy_source_sha256=sha(legacy.read_bytes()),
            protocol_sha256=sha((source/PROTOCOL).read_bytes()),production_memory_limit_unchanged=True)
    except Exception:result['error']=traceback.format_exc()
    result.update(service_jobs=jobs,observations=observations)
    (artifacts/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    (out/'result.json').write_bytes((artifacts/'result.json').read_bytes())
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
