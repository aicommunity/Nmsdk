"""Probe a peer with a private Git receiver created by the Scheduler user.

Existing AX SDK is read only. New metadata stay in this attempt's own C:
directory; one small exchange witness may be written to the identified .15E.
This does not qualify a runtime, numerical equivalence or scientific dispatch.
"""
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-peer529-source-01'
RECEIVER=OWN/'git-receiver'
NODE=socket.gethostname().upper()
OUT=C/('p8-peer529-'+NODE.lower()+'-01')
JOB=OUT/'owned-job'
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
BASE='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
MIB,GIB=1024**2,1024**3
MARKER=dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4')
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(condition,reason):
    if not condition:raise ValueError('P8_peer529_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
        (after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path):
    need(0<Path(path).stat().st_size<=MIB,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=MIB,'bounded_output')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def git(repo,*args):
    done=subprocess.run([str(GIT),'-C',str(repo),*args],capture_output=True,timeout=120,creationflags=0x08000000)
    if done.returncode:
        path=OUT/('git-refusal-'+str(os.getpid())+'-'+str(len(list(OUT.glob('git-refusal-*.json'))))+'.json')
        save(path,dict(repository=str(repo),arguments=list(args),returncode=done.returncode,
            stdout=done.stdout[:32768].decode('utf-8',errors='replace'),stderr=done.stderr[:32768].decode('utf-8',errors='replace')))
    need(done.returncode==0 and len(done.stdout)+len(done.stderr)<=4*MIB,'bounded_git_read')
    return done.stdout


def blob(repo,commit,path):return git(repo,'show',commit+':'+path)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def declaration():
    need(os.name=='nt' and NODE in ('MINIPC','RYZEN7-5825U'),'authorized_peer_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_peer529_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(RECEIVER,own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    need(git(RECEIVER,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(RECEIVER/'Bin',own['bin_commit'],own['policy_workspace_path']) and p==dict(
        kind='axone_P8_peer529_session_readiness',schema_version=1,authorized_peers=['MINIPC','RYZEN7-5825U'],
        receiver_created_by_actual_scheduler_user=True,original528_attempt_immutable=True,
        read_only_SDK=str(SDK),SDK_root=BASE,storage_marker=MARKER,storage_id=ARCHIVE,
        storage_roots=[r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'],
        maximum_exchange_bytes=4096,maximum_output_bytes=16*MIB,
        compiler_allowed=False,models_allowed=False,Native_allowed=False,new_claims_allowed=False,
        runtime_admitted=False,numerical_equivalence_attested=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=900)),'published_scope')
    need(git(SDK,'rev-parse','HEAD').decode().strip()==BASE,'read_only_SDK_basis')
    for path in ('Scripts/StructTrain/AxoneTimeLearner/windows_owned_worker.py',
        'Scripts/StructTrain/TimeLearner/windows_process.py','Scripts/StructTrain/TimeLearner/runtime.py'):
        need((SDK/path).read_bytes()==blob(SDK,BASE,path),'old_SDK_execution_helpers')
    sys.path.insert(0,str(SDK));return own,p


def bootstrap_receiver():
    """Import only two small finite packs; no existing checkout/config changes."""
    need(os.name=='nt' and NODE in ('MINIPC','RYZEN7-5825U') and
        os.environ.get('USERNAME','').casefold()=='user','actual_authorized_scheduler_user')
    need(not RECEIVER.exists(),'fresh_user_owned_receiver')
    source=read(OWN/'source.json');packs=source['packs']
    need(len(packs)==2 and {r['name'] for r in packs}=={'root.pack','Bin.pack'} and
        [r['repository_path'] for r in packs]==['','Bin'],'finite_two_pack_inventory')
    imported=[]
    for row in packs:
        path=OWN/row['name'];need(0<row['bytes']<=MIB and
            record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_bounded_source_pack')
        target=RECEIVER/row['repository_path'];target.mkdir(parents=True,exist_ok=False)
        result=subprocess.run([str(GIT),'init','--bare','--quiet',str(target)],capture_output=True,timeout=60,creationflags=0x08000000)
        need(result.returncode==0,'own_git_init')
        with path.open('rb') as stream:
            result=subprocess.run([str(GIT),'-C',str(target),'index-pack','--stdin'],stdin=stream,
                capture_output=True,timeout=120,creationflags=0x08000000)
        need(result.returncode==0 and len(result.stdout)+len(result.stderr)<=65536,'own_finite_pack_import')
        imported.append(dict(repository=str(target),pack=ref(path),index_pack_stdout=result.stdout.decode().strip()))
    save(OUT/'user-owned-Git-bootstrap.json',dict(complete=True,node=NODE,user=os.environ['USERNAME'],
        imported=imported,global_safe_directory_modified=False,old_receivers_and_SDKs_modified=False))


def resources():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),*[(v,ctypes.c_ulonglong) for v in
            ('total_physical','available_physical','total_pagefile','available_pagefile','total_virtual','available_virtual','available_extended')]]
    value=Memory();value.length=ctypes.sizeof(value)
    need(bool(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value))),'memory_status')
    done=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
        '$ProgressPreference=\'SilentlyContinue\';Get-CimInstance Win32_Processor|Select-Object NumberOfCores,NumberOfLogicalProcessors|ConvertTo-Json -Compress'],
        capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and len(done.stdout)<=4096,'bounded_CPU_inventory')
    return dict(total_physical_bytes=value.total_physical,available_physical_bytes=value.available_physical,
        processors=json.loads(done.stdout),logical_processors_python=os.cpu_count())


def exchange(policy,source):
    rows=[];witness=None
    for prefix in policy['storage_roots']:
        root=Path(prefix);item=dict(root=prefix,marker_verified=False,write_verified=False)
        try:
            need(record(root/'archive.root.json')==MARKER,'exact_authoritative_marker_bytes')
            marker=read(root/'archive.root.json');need(marker['archive_id']==ARCHIVE and
                marker['computer']=='AQUA3060' and marker['volume_serial']=='CC129017' and
                marker['file_system']=='NTFS','authoritative_storage_identity')
            item['marker_verified']=True
            if witness is None:
                target=root/'Reviews'/('p8-peer529-'+NODE.lower()+'-01')
                need(target.parent.is_dir() and not target.exists(),'fresh_own_exchange_directory')
                target.mkdir(exist_ok=False)
                payload=dict(kind='axone_P8_peer529_exchange_witness',schema_version=1,node=NODE,
                    source_root=source['root_commit'],source_bin=source['bin_commit'],storage_id=ARCHIVE,
                    models_executed=False,Native_executed=False,scientific_execution_admitted=False)
                raw=(json.dumps(payload,sort_keys=True,indent=2)+'\n').encode();need(len(raw)<=policy['maximum_exchange_bytes'],'small_exchange')
                path=target/'witness.json'
                with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
                need(path.read_bytes()==raw,'exchange_actual_readback');witness=ref(path);item['write_verified']=True
            else:item['same_marker_as_written_root']=True
        except Exception:item['error']=traceback.format_exc()
        rows.append(item)
    return dict(candidates=rows,witness=witness,write_verified=witness is not None,global_mounts_or_credentials_modified=False)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,
        claims_created=False,runtime_admitted=False,numerical_equivalence_attested=False,
        peer_scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=declaration()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        snapshot=dict(node=NODE,user=os.environ.get('USERNAME'),resources=resources(),
            python=ref(sys.executable),Git=ref(GIT),old_SDK=str(SDK),old_SDK_mutated=False)
        need(snapshot['user'].casefold()=='user','actual_scheduler_user')
        try:snapshot['old_source_closure']=source_closure(SDK);snapshot['old_SDK_immutable']=True
        except Exception:snapshot.update(old_SDK_immutable=False,old_source_closure_error=traceback.format_exc())
        snapshot['shared_storage']=exchange(p,own);save(OUT/'session-readiness.json',snapshot)
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'audit_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            node=NODE,session_readiness=ref(OUT/'session-readiness.json'),
            shared_storage_write_verified=snapshot['shared_storage']['write_verified'],
            old_SDK_immutable=snapshot['old_SDK_immutable'],
            clean_longwall_SDK_and_runtime_and_numerical_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_peer_readiness');OUT.mkdir(exist_ok=False)
    bootstrap_receiver();own,p=declaration()
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_peer529_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=900) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
