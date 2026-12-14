"""Copy the complete closed first startup17 to .15, without another model run."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='RYZEN7-5825U';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
OWN=C/'startup17-export320-source-01';OUT=C/'startup17-export320-01';OWNER=C/'startup17-export320-owner-01'
NATIVE=Path(r'C:\Projects\nmsdk-axone-staging\startup17-d23-n14-01')
CENTRAL=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\startup17-d23-n14-01')
META=C/'startup17-export320-git-01';GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_closed_startup17_byte_consolidation',finished=False,complete=False,
        models_executed=False,native_repeated=False,full_P8_accepted=False,original_node_files_modified=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        assert not META.exists()
        done=subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000);assert done.returncode==0
        pack=OWN/own['pack']['name'];assert record(pack)=={key:own['pack'][key] for key in ('bytes','sha256')}
        with pack.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0;(META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
        raw=subprocess.check_output([str(GIT),'-C',str(META),'show',own['root_commit']+':'+own['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes()
        helper=C/'portable-native317-source-01/portable_startup17.py'
        declaration=read(C/'portable-native317-source-01/source.json');row=next(row for row in declaration['files'] if row['name']==helper.name)
        assert record(helper)=={key:row[key] for key in ('bytes','sha256')}
        spec=importlib.util.spec_from_file_location('portable_startup17_copy_io',helper);io=importlib.util.module_from_spec(spec);spec.loader.exec_module(io)
        before=source_closure(SDK)
        owner_path=C/'portable-native317-owner-01/result.json';owner=read(owner_path);job=owner['owned_job']
        assert owner['finished'] and not owner['complete'] and job['all_processes_closed'] and job['returncode']==1 and not job['descendants_terminated']
        process=read(NATIVE/'native-gate/process/result.json')
        assert process['all_processes_closed'] and process['validity']=='valid' and process['returncode']==1 and not process['descendants_terminated']
        assert process['cooperative_capture']=='completed' and process['runtime_provenance']=='loaded_files_captured'
        actual=read(NATIVE/'result.json');assert actual['finished'] and actual['complete'] and not actual['native_checks_passed']
        assert actual['gate']['validity']=='valid' and actual['gate']['inventory']['observed']==actual['gate']['inventory']['expected']==17
        assert len(actual['gate']['inventory']['failed_test_ids'])==16
        assert record(NATIVE/'first-native-claim.json')==record(CENTRAL/'first-native-claim.json')==dict(bytes=4415,sha256='14a202b09da0e2d3655f4a8ccb321b9ca94bffe880e7c5bb595a060cfd14012f')
        marker=read(Path(r'Y:\Nmsdk-AxoneTimeLearner-Data\archive.root.json'))
        assert marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017'
        # The closed guard measured <1GiB. Reuse its qualified extended-path
        # scanner with an explicit 2GiB transport bound; copy every actual file.
        files=io.inventory(NATIVE);expected=dict(files);sources={name:io.io_path(NATIVE/name) for name in files}
        extras={'node-owner/result.json':owner_path,'node-owner/source.json':C/'portable-native317-source-01/source.json'}
        for name in ('result.json','owned-process.json','request.json','limits-before-exec.json','limits-after.json'):
            extras['node-owner/worker-'+name]=C/'portable-native317-job-01'/name
        for name,path in extras.items():assert name not in expected;expected[name]=record(path);sources[name]=path
        total=sum(row['bytes'] for row in expected.values());assert total<=2*1024**3
        assert shutil.disk_usage(CENTRAL).free>=64*1024**3+total
        existing=io.inventory(CENTRAL);assert set(existing)<=set(expected)
        for name,row in existing.items():assert row==expected[name]
        copied=0
        for name,row in expected.items():
            target=io.io_path(CENTRAL/name);target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                with sources[name].open('rb') as incoming,target.open('xb') as outgoing:
                    while block:=incoming.read(1024**2):copied+=len(block);assert copied<=2*1024**3;outgoing.write(block)
            assert io.record(target)==row
        assert io.inventory(CENTRAL)==expected and io.inventory(NATIVE)==files and source_closure(SDK)==before
        save(OUT/'canonical-files.json',expected)
        state.update(complete=True,producer_root=own['root_commit'],original_native_files=len(files),canonical_files=len(expected),canonical_bytes=total,
            all_files_sha_verified=True,old_node_owner_closed=True,original_node_source_and_data_unchanged=True,
            native17_passed=False,native17_cases=17,native17_failed=16,canonical_inventory_record=record(OUT/'canonical-files.json'),
            central_seal_and_quantity_accounting_still_required=True,independent_engineering_reader_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_closed_startup17_copy_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'startup17-export320-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=1800) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert job['all_processes_closed'] and job['returncode']==0 and job['validity']=='valid' and not job['descendants_terminated']
        assert read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
