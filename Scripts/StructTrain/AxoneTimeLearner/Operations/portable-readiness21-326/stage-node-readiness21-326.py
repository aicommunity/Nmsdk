"""Stage one exact portable SDK/runtime on .14; never start Native or a compiler."""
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
import traceback
import zipfile

assert socket.gethostname().upper()=='RYZEN7-5825U';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
OWN=C/'readiness21-node326-source-01';OWNER=C/'readiness21-node326-owner-01';OUT=C/'readiness21-node326-stage-01'
META=C/'readiness21-node326-git-01';SHARED_BASE=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21')
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');os.environ['GIT_NO_LAZY_FETCH']='1'
sys.path[:0]=[str(OWN),str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path,maximum=1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def git(*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(META),*args],creationflags=0x08000000)


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_portable_readiness326_node_staging',finished=False,complete=False,models_executed=False,
        native21_started=False,compiler_executed=False,own_or_user_drive_changed=False,original_g09_promoted=False,
        scientific_numeric_equivalence_attested=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        assert type(own['bundle_directory']) is str and re.fullmatch(r'326-[0-9]{2}',own['bundle_directory'])
        shared=SHARED_BASE/own['bundle_directory']
        assert not META.exists()
        done=subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000);assert done.returncode==0
        pack=OWN/own['pack']['name'];assert record(pack)=={k:own['pack'][k] for k in ('bytes','sha256')}
        with pack.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        (META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
        assert git('show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        for row in own['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            assert git('show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes();ast.parse(path.read_bytes())
        import portable_readiness21 as portable
        assert Path(portable.__file__).resolve()==(OWN/'portable_readiness21.py').resolve()
        old={n:source_closure(BASE.parent/n) for n in ('0af2f8e0','2afbe214','b80d969b','d23db61e')}
        assert record(OWN/'expected-index.json')==own['index_record']==record(shared/'index.json')
        index=read(OWN/'expected-index.json')
        assert index['kind']=='axone_portable_readiness21_bundle_index' and index['producer_root']==own['bundle_root_commit'] and index['compiled_root']==portable.ROOT
        assert index['models_executed'] is index['native21_started'] is index['runtime_execution_allowed'] is False
        assert index['contents']['name']=='contents.json' and index['package']['name']=='readiness21.zip'
        assert record(shared/'contents.json')=={k:index['contents'][k] for k in ('bytes','sha256')}
        value=portable.validate(read(shared/'contents.json',64*1024**2))
        assert value['producer_root']==own['bundle_root_commit'] and len(value['files'])==index['member_count'] and value['total_bytes']==index['uncompressed_bytes']
        marker=read(Path(r'Y:\Nmsdk-AxoneTimeLearner-Data\archive.root.json'))
        assert marker['archive_id']==portable.ARCHIVE and marker['volume_serial']=='CC129017' and marker['computer']=='AQUA3060'
        assert shutil.disk_usage('C:/').free>=64*1024**3+2*portable.MAX_BYTES
        for path in (portable.SDK,portable.RUNTIME,portable.PACKAGE):
            assert not path.exists()
            for parent in path.parents:assert not parent.is_symlink() and not parent.is_junction()
        archive=OUT/'readiness21.zip';shutil.copyfile(shared/'readiness21.zip',archive)
        assert record(archive)=={k:index['package'][k] for k in ('bytes','sha256')}
        for path in (portable.SDK,portable.RUNTIME,portable.PACKAGE):path.mkdir(parents=True,exist_ok=False)
        total=0
        with zipfile.ZipFile(archive) as source:
            infos=source.infolist();assert len(infos)==len(value['files']) and len({i.filename for i in infos})==len(infos)
            assert {i.filename for i in infos}==set(value['files'])
            for info in infos:
                portable.member(info.filename);row=value['files'][info.filename]
                assert not info.is_dir() and not info.flag_bits&1 and ((info.external_attr>>16)&0o170000) in (0,0o100000)
                assert info.file_size==row['bytes'];target=portable.io_path(portable.destination(info.filename))
                target.parent.mkdir(parents=True,exist_ok=True)
                with source.open(info) as inp,target.open('xb') as out:
                    while block:=inp.read(1024**2):
                        total+=len(block);assert total<=value['total_bytes'];out.write(block)
                assert record(target)==row
        assert total==value['total_bytes']
        # A file-only ZIP omits the empty refs directories of detached SDK Git
        # stores. Recreate only this fixed Git structure; no file/HEAD changes.
        for name in value['files']:
            if name.startswith('sdk/') and name.endswith('/.git/HEAD'):
                meta=portable.destination(name).parent
                for directory in ('refs/heads','refs/tags','objects/info'):(meta/directory).mkdir(parents=True,exist_ok=True)
        assert portable.inventory(portable.RUNTIME)==value['runtime_files']
        template=read(portable.PACKAGE/'attestation/runtime-template.json')
        assert source_closure(portable.SDK)==template['source_closure']
        assert template['source_closure']['root']['head']==portable.ROOT
        assert template['source_closure']['Bin']['head']==portable.BIN and template['source_closure']['Libraries/Nmsdk-PulseLib']['head']==portable.PULSE
        assert record(portable.PACKAGE/'compiler/cl.exe')==dict(bytes=template['compiler']['size'],sha256=template['compiler']['sha256'])
        actual={}
        for label,base in (('sdk',portable.SDK),('runtime',portable.RUNTIME),('attestation',portable.PACKAGE/'attestation'),('compiler',portable.PACKAGE/'compiler')):
            actual.update({label+'/'+name:row for name,row in portable.functional(portable.inventory(base)).items()})
        assert actual==portable.functional(value['files'])
        assert old=={n:source_closure(BASE.parent/n) for n in old}
        save(OUT/'bundle-index.json',index)
        state.update(complete=True,producer_root=own['root_commit'],bundle_producer_root=own['bundle_root_commit'],compiled_root=portable.ROOT,
            source_closure=template['source_closure'],source_path=str(portable.SDK),runtime_path=str(portable.RUNTIME),
            copied_files=len(value['files']),copied_bytes=total,runtime_files=value['runtime_file_count'],
            index_record=own['index_record'],all_four_previous_axonal_sdks_unchanged=True,complete_functional_inventory_verified=True,
            stage_is_not_native_admission=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_readiness326_node_stage_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'readiness21-node326-stage-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
