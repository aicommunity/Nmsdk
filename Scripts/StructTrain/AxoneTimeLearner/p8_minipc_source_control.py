"""One-use MINIPC metadata bootstrap from the verified old b80 SDK.

No scientific admission, model, Native invocation or existing SDK mutation.
Each caller publishes its exact protocol and keeps an independent receiver.
"""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

MIB,GIB=1024**2,1024**3
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/b80d969b'
GIT=(Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    if socket.gethostname().upper()=='AQUA3060' else Path(r'C:\Program Files\Git\cmd\git.exe'))
SDK_ROOT='b80d969ba8fdd93227673bb6a48047aa28b70c42'


def need(condition,reason):
    if not condition:raise ValueError('P8_peer_control_'+reason)


def record(path):
    path=Path(path);before=path.stat();need(path.is_file() and not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
        (after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file');return dict(bytes=before.st_size,sha256=sha)


def ref(path):return dict(path=str(path),**record(path))


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_output')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False)


class PeerControl:
    def __init__(self,stage,entry,protocol,*,source_files):
        self.stage,self.entry,self.protocol,self.source_files=stage,Path(entry),protocol,source_files
        self.node=socket.gethostname().upper();need(os.name=='nt' and self.node==protocol['node'] and
            self.node in ('MINIPC',),'authorized_declared_executor')
        need(stage==573 and protocol['kind']=='axone_P8_peer573_metadata_only_MINIPC_SDK' and
            protocol['compiler_allowed'] is protocol['models_allowed'] is protocol['Native_allowed'] is
            protocol['new_claims_allowed'] is False and protocol['runtime_admitted'] is False and
            protocol['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600),
            'metadata_only_bootstrap_never_old_SDK_science')
        self.own=C/('p8-peer'+str(stage)+'-source-01');self.receiver=self.own/'git-receiver'
        self.out=C/('p8-peer'+str(stage)+'-'+self.node.lower()+'-01');self.job=self.out/'owned-job';self.sequence=0
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        sys.path.insert(0,str(SDK))

    def command(self,*args,stdin=None):
        done=subprocess.run([str(GIT),*args],stdin=stdin,capture_output=True,timeout=600,creationflags=0x08000000)
        need(len(done.stdout)+len(done.stderr)<=4*MIB,'bounded_git_output')
        label='git-'+str(os.getpid())+'-'+str(self.sequence);self.sequence+=1
        for suffix,data in [('stdout.log',done.stdout),('stderr.log',done.stderr)]:
            with (self.out/(label+'-'+suffix)).open('xb') as stream:stream.write(data)
        need(done.returncode==0,'actual_git_read_or_private_import');return done.stdout

    def blob(self,repo,commit,path):return self.command('-C',str(repo),'show',commit+':'+path)

    def bootstrap(self):
        need(os.environ.get('USERNAME','').casefold()=='user' and not self.receiver.exists(),'fresh_actual_User_receiver')
        packs=read(self.own/'source.json')['packs']
        need(len(packs)==2 and [r['name'] for r in packs]==['root.pack','Bin.pack'] and
            [r['repository_path'] for r in packs]==['','Bin'],'finite_two_pack_inventory')
        for row in packs:
            path=self.own/row['name'];need(0<row['bytes']<=MIB and record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_source_pack')
            target=self.receiver/row['repository_path'];target.mkdir(parents=True,exist_ok=False)
            self.command('init','--bare','--quiet',str(target))
            with path.open('rb') as stream:self.command('-C',str(target),'index-pack','--stdin',stdin=stream)
        save(self.out/'user-owned-Git-bootstrap.json',dict(complete=True,node=self.node,user=os.environ['USERNAME'],
            global_safe_directory_modified=False,old_receivers_and_SDKs_modified=False))

    def declaration(self):
        own,p=read(self.own/'source.json'),read(self.own/'protocol.json')
        need(own['kind']=='axone_P8_peer'+str(self.stage)+'_source' and len(own['files'])==self.source_files,'source_descriptor')
        for row in own['files']:
            path=self.own/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
                path.read_bytes()==self.blob(self.receiver,own['root_commit'],row['workspace_path']),'source_bytes')
            if path.suffix=='.py':ast.parse(path.read_bytes())
        need(self.entry.read_bytes()==(self.own/self.entry.name).read_bytes(),'actual_entry')
        need(self.command('-C',str(self.receiver),'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit'],'source_gitlink')
        need((self.own/'protocol.json').read_bytes()==self.blob(self.receiver/'Bin',own['bin_commit'],own['policy_workspace_path']) and
            p==self.protocol,'exact_published_protocol')
        for path in ('Scripts/StructTrain/AxoneTimeLearner/windows_owned_worker.py',
            'Scripts/StructTrain/TimeLearner/windows_process.py','Scripts/StructTrain/TimeLearner/runtime.py'):
            need((SDK/path).read_bytes()==self.blob(SDK,SDK_ROOT,path),'actual_clean_SDK_helpers')
        return own,p

    def run(self):
        need(not sys.argv[1:],'explicit_owned_entry');self.out.mkdir(exist_ok=False);self.bootstrap();self.declaration()
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        api=load('P8_peer'+str(self.stage)+'_bounded_query',self.own/'bounded_windows_job_membership.py');observations=[]
        limits=self.protocol['limits']
        with OwnedWorker(python=sys.executable,entry=self.entry,arguments=['--worker'],output=self.job,
            memory_bytes=limits['memory_bytes'],maximum_processes=limits['maximum_processes'],maximum_wall_seconds=limits['maximum_wall_seconds']) as job:
            api.install(job,observations);closed=job.wait()
        save(self.out/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
        save(self.out/'owner.json',closed);return 0 if natural(closed) else 1
