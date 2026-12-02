"""Preserve closed interrupted P6 bytes; never admit a failed Native result."""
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
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-prefix-preservation-v1.json'
BRANCH='work/axone_timelearner/105-p6-prefix-preservation';ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,reason):
    if not value:raise ValueError(reason)


def read(path):return json.loads(Path(path).read_bytes())


def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2);f.write('\n')


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True,timeout=120)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-1600:]);return p.stdout


def inventory(root):
    result={}
    need(not root.is_symlink() and not root.is_junction(),'prefix_reparse_root')
    for p in sorted(root.rglob('*')):
        need(not p.is_symlink() and not p.is_junction(),'prefix_reparse_member')
        if not p.is_file():continue
        before=p.stat();h=hashlib.sha256()
        with p.open('rb') as f:
            for block in iter(lambda:f.read(1024**2),b''):h.update(block)
        after=p.stat();need((before.st_size,before.st_mtime_ns,before.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino),'prefix_file_changed')
        result[p.relative_to(root).as_posix()]=dict(bytes=after.st_size,sha256=h.hexdigest())
    return result


def preserve(source,archive):
    cfg=read(source/PROTOCOL)
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();open_job=C.WinDLL('kernel32',use_last_error=True).OpenJobObjectW
    open_job.restype=api.W.HANDLE;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
    report=read(DATA/cfg['group_result']);manifest=read(DATA/cfg['group_directory']/'manifest.json')
    need(report['group_id']==manifest['group_id']==cfg['group_id'] and report['all_owned_worker_jobs_closed'] is True and
        report['all_workers_completed'] is False and report['stop_reason']=='coordinator_private_commit_threshold','prefix_exact_negative_group')
    need(len(report['workers'])==len(manifest['workers'])==len(cfg['attempt_ids'])==10 and
        all(w['all_processes_closed'] and w['execution']=='cancelled' and w['returncode']==1460 for w in report['workers'].values()),'prefix_ten_cancelled_closed_workers')
    names={w['job_name'] for w in manifest['workers']};roots={n:DATA/'NativeChecks'/n for n in cfg['attempt_ids']}
    for root in roots.values():
        need(root.parent==DATA/'NativeChecks' and root.resolve()==root,'prefix_original_scope')
        runtime=read(root/'runtime.json');need(runtime['source_closure']['root']['head']==cfg['sdk_commit'],'prefix_original_sdk')
        names.add(read(root/'native-gate/process/owned-process.json')['job_name'])
    def closure():
        result=[]
        for name in sorted(names):
            C.set_last_error(0);handle=open_job(4,False,name)
            if handle:
                try:need(not api.pids(handle),'prefix_job_still_live');state='opened_empty'
                finally:api.close(handle)
            else:need(C.get_last_error()==2,'prefix_job_closure_unknown');state='object_absent'
            result.append(dict(job_name=name,state=state))
        return result
    need(len(names)==20,'prefix_twenty_distinct_jobs');before_closure=closure()
    before={n:inventory(p) for n,p in roots.items()};total=sum(v['bytes'] for rows in before.values() for v in rows.values())
    need(0<total<=cfg['maximum_primary_bytes'] and shutil.disk_usage(DATA).free>=cfg['minimum_E_free_bytes']+total,'prefix_size_or_disk_reserve')
    observations=[]
    for n,root in roots.items():
        shutil.copytree(root,archive/'primary'/n)
        folder=next((root/'native-gate/native/AxoneAllSpansLocalM4Evaluation').iterdir())
        files={p.name for p in folder.iterdir() if p.is_file()};triples=[]
        for name in files:
            if name.endswith('.csv.zlib'):
                stem=name[:-9]
                if stem+'-observation.json.zlib' in files and stem+'-physical.json.zlib' in files:triples.append(stem)
        observations.append(dict(attempt_id=n,case_id=folder.name,candidate_window_triples=sorted(triples),
            final_native_result_present=(root/'result.json').exists(),final_study_present=(folder/'study.json').exists()))
    after={n:inventory(p) for n,p in roots.items()};copied={n:inventory(archive/'primary'/n) for n in roots}
    need(before==after==copied,'prefix_copy_or_original_changed');after_closure=closure()
    write(archive/'primary-inventory.json',before);write(archive/'original-group-result.json',report)
    write(archive/'original-group-manifest.json',manifest);write(archive/'kernel-closure.json',dict(before=before_closure,after=after_closure))
    return dict(primary_files=sum(map(len,before.values())),primary_bytes=total,cases=observations,
        originals_unchanged=True,copy_bytewise_verified=True,exact_jobs_checked=20)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit');p.add_argument('--output',type=Path);p.add_argument('--worker',action='store_true');p.add_argument('--source-root',type=Path);p.add_argument('--archive',type=Path)
    a=p.parse_args();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','prefix_server15_required');sys.dont_write_bytecode=True
    if a.worker:
        source=a.source_root.resolve(strict=True);sys.path.insert(0,str(source))
        result=dict(complete=False)
        try:result.update(preserve(source,a.archive),complete=True)
        except Exception:result['error']=traceback.format_exc()
        write('preservation-result.json',result);return 0 if result['complete'] else 1
    out=a.output.resolve();need(re.fullmatch('[0-9a-f]{40}',a.root_commit) and out.parent==CONTROL and not out.exists(),'prefix_fresh_controller')
    out.mkdir();source=out/'source';archive=DATA/'Experiments'/out.name;need(not archive.exists(),'prefix_fresh_archive');archive.mkdir()
    git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH);bin_head=git(ROOT,'ls-tree',a.root_commit,'Bin').decode().split()[2]
    names=[SCRIPTS+n for n in ['Preserve-Server15P6Prefix.py','windows_owned_worker.py','Seal-Server15Attempt.py']]
    names+=[n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py')]
    for repo,head,selected in [(ROOT,a.root_commit,names),(ROOT/'Bin',bin_head,[PROTOCOL])]:
        raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+(n[4:] if repo!=ROOT else n)+'\n' for n in selected).encode());offset=0
        for name in selected:
            end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','prefix_source_missing')
            size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2;need(len(payload)==size and raw[offset-1:offset]==b'\n','prefix_source_truncated')
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
        need(offset==len(raw),'prefix_source_trailing_bytes')
    need((source/SCRIPTS/'Preserve-Server15P6Prefix.py').read_bytes()==Path(__file__).read_bytes(),'prefix_unpublished_producer')
    sys.path.insert(0,str(source));owned=load('prefix_worker',source/SCRIPTS/'windows_owned_worker.py');seal=load('prefix_seal',source/SCRIPTS/'Seal-Server15Attempt.py');seal.root_identity(DATA,ARCHIVE)
    cfg=read(source/PROTOCOL);need(cfg['kind']=='axone_interrupted_p6_prefix_preservation_protocol' and cfg['schema_version']==1,'prefix_protocol')
    with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'Preserve-Server15P6Prefix.py',
        arguments=['--worker','--source-root',str(source),'--archive',str(archive)],output=out/'preserve-job',**cfg['service_profile']) as job:closed=job.wait()
    phase=read(out/'preserve-job/preservation-result.json')
    accepted=closed['all_processes_closed'] and closed['execution']=='completed' and closed['validity']=='valid' and closed['returncode']==0 and phase['complete']
    result=dict(kind='axone_interrupted_p6_prefix_preservation',schema_version=1,root_commit=a.root_commit,bin_commit=bin_head,
        analysis_complete=accepted,preservation=phase,service_job=closed,classification_attested=False,failed_native_accepted=False,
        new_training=False,models_executed=False,original_attempts_mutated=False)
    write(archive/'result.json',result);write(out/'result.json',result)
    shutil.copytree(source,archive/'producer');shutil.copytree(out/'preserve-job',archive/'service-job')
    print(json.dumps({k:result[k] for k in ['analysis_complete','classification_attested']}));return 0 if accepted else 1


if __name__=='__main__':raise SystemExit(main())
