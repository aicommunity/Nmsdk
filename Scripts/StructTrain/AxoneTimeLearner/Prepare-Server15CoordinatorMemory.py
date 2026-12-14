"""Qualify real Windows coordinator memory without running neuron models."""
import argparse
import ast
import hashlib
import importlib.util
import json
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
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-coordinator-memory-v1.json'
BRANCH='work/axone_timelearner/103-coordinator-memory'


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
    result=dict(kind='axone_coordinator_memory_qualification',schema_version=1,root_commit=a.root_commit,
        analysis_complete=False,models_executed=False,new_training=False,closed_attempts_mutated=False)
    jobs=[];observations={}
    try:
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        bin_head=git(ROOT,'ls-tree',a.root_commit,'Bin').decode().split()[2]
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
