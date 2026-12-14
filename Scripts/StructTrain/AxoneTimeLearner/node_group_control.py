"""Finite ten-worker physical qualification; no scientific matrix dispatch."""
from __future__ import annotations
import ctypes as C
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import time

ROOT='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77'
PROFILE='windows_node_parallel_m4_v1'
TEST='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
NODES={'MINIPC':'n08','RYZEN7-5825U':'n14'}
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
GIB=1024**3;MIB=1024**2
LIMITS=dict(native_memory_bytes=GIB,worker_memory_bytes=1280*MIB,coordinator_memory_bytes=512*MIB,
    aggregate_memory_bytes=13*GIB,minimum_free_memory_bytes=2*GIB,native_wall_seconds=1800,
    worker_wall_seconds=2100,barrier_wall_seconds=300,maximum_processes=8,maximum_workers=10,
    maximum_primary_bytes=64*MIB,maximum_log_bytes=2*MIB,reserved_primary_bytes=256*MIB,
    group_metadata_bytes=128*MIB,minimum_local_free_bytes=32*GIB,minimum_archive_free_bytes=64*GIB)
PRODUCERS=('Run-AxoneNodeGroupControl.py','Run-AxoneNodeGroupSlot.py','node_group_control.py',
    'node_archive_drive.py','windows_group_coordinator.py','windows_group_reservation.py','windows_owned_worker.py',
    'Run-AxoneMetadataWorker.py','Launch-AxoneNodeGroupControl.ps1')


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def write(path,value):
    with Path(path).open('xb')as stream:
        stream.write((json.dumps(value,indent=2,allow_nan=False)+'\n').encode());stream.flush();os.fsync(stream.fileno())
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def tag():
    node=socket.gethostname().upper();need(node in NODES,'node_group_declared_node');return NODES[node]
def label(node_tag,index):return 'node-group-2afbe214-'+node_tag+'-p'+str(index).zfill(2)+'-01'
def group_label(node_tag):return 'node-group-2afbe214-'+node_tag+'-01'
def sdk():return Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
def local_data(node_tag):return Path(r'C:\Projects\nmsdk-axone-staging')/(node_tag+'-2af-01')
def registry():return Path(r'C:\Projects\nmsdk-axone-control\ng188-01')


def reference(data,value):
    name=value['archive_relative'];need(type(name)is str and ':'not in name and not name.startswith(('/','\\')) and
        '..'not in name.replace('\\','/').split('/'),'node_group_reference_escape')
    path=data/name;need(record(path)=={k:value[k]for k in ('bytes','sha256')},'node_group_reference_changed:'+name);return path


def validate_group(contract,node):
    need(node in NODES and contract.get('execution_node')==node,'node_group_exact_node')
    need(contract.get('kind')=='axone_windows_node_group_control_contract' and contract.get('schema_version')==1 and
        contract.get('compiled_root_commit')==ROOT and contract.get('execution_profile')==PROFILE and
        contract.get('models_requested')is True and contract.get('scientific_matrix_executed')is False and
        contract.get('expected_test_id')==TEST,'node_group_finite_control_scope')
    need(contract.get('execution_limits')==LIMITS,'node_group_fixed_limits')
    slots=contract.get('slots');need(type(slots)is list and len(slots)==10 and
        [v['case_id']for v in slots]==['p'+str(i).zfill(2)for i in range(10)] and
        [v['attempt_id']for v in slots]==[label(NODES[node],i)for i in range(10)],'node_group_exact_ten_slots')
    for r in slots:
        need(set(r)=={'case_id','attempt_id','configuration'} and
            r['configuration']['workspace_path']==BASE+'execution/node-group-control-v1/'+NODES[node]+'/'+r['case_id']+'.json',
            'node_group_slot_configuration_scope')
    records=contract.get('producer_records');need(type(records)is list and len(records)==len(PRODUCERS) and
        {r['workspace_path']for r in records}=={SCRIPTS+n for n in PRODUCERS},'node_group_exact_producers')


def producer_files(contract):
    own=Path(__file__).resolve().parent
    for r in contract['producer_records']:
        raw=(own/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],
            'node_group_producer_changed:'+r['workspace_path'])


def environment():
    sys.dont_write_bytecode=True
    need(os.name=='nt' and sys.version_info[:3]==(3,13,17) and
        Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),'node_group_private_python')
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(sdk()),str(sdk()/SCRIPTS)]
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_NO_LAZY_FETCH='1',
        GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_OPTIONAL_LOCKS='0')
    os.environ['PATH']=r'C:\Program Files\Git\cmd'+os.pathsep+os.environ.get('PATH','')


def archive():
    metadata=load(Path(__file__).parent/'Run-AxoneMetadataWorker.py','group_archive_metadata')
    data=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True);metadata.verify_shared_volume(data)
    return data,metadata.verify_shared_volume


def memory():
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();value=api.Memory();value.length=C.sizeof(value);api.check(api.memory_status(C.byref(value)))
    return dict(available_physical_bytes=int(value.available_physical),total_physical_bytes=int(value.total_physical),
        monotonic_seconds=time.monotonic(),utc=datetime.now(timezone.utc).isoformat())


def enough(sample):return sample['available_physical_bytes']>=LIMITS['aggregate_memory_bytes']+LIMITS['minimum_free_memory_bytes']


def two_memory_samples():
    samples=[memory()];time.sleep(1);samples.append(memory());return samples


def files(directory):
    values={}
    for path in sorted(Path(directory).rglob('*')):
        need(not path.is_symlink() and not path.is_junction(),'node_group_output_reparse')
        if path.is_file():values[path.relative_to(directory).as_posix()]=record(path)
    return values


def output_bytes(output):
    total=logs=0
    for path in output.rglob('*'):
        try:
            if not path.is_file():continue
            size=path.stat().st_size
        except FileNotFoundError:continue
        total+=size
        if path.suffix=='.log':logs+=size
    return total,logs


def copy_closed(source,destination):
    before=files(source);destination.mkdir(parents=True,exist_ok=True)
    for relative,r in before.items():
        target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():need(record(target)==r,'node_group_existing_copy_changed:'+relative)
        else:shutil.copy2(source/relative,target)
    need(files(source)==before==files(destination),'node_group_copy_inventory_changed')
    return dict(file_count=len(before),total_bytes=sum(r['bytes']for r in before.values()),files=before)
