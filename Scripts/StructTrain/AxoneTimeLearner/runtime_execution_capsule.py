"""Copy an immutable execution directory, preserving binaries and excluding link/debug artifacts."""
from __future__ import annotations
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import socket

POLICY=dict(kind='axone_execution_runtime_policy',schema_version=1,
    excluded_extensions=['.exp','.ilk','.lib','.pdb'],
    required_files=['NeuroModelerConsole.exe','NeuroModelerConsole.ini','Qt5Core.dll','Qt5SerialPort.dll','Test_PulseLib_StorageComponents.exe'],
    maximum_total_runtime_copy_bytes=17179869184,all_other_files_and_relative_paths_preserved=True,
    model_execution_allowed=False,native_loaded_file_capture_still_required=True)


def need(value,reason):
    if not value:raise RuntimeError(reason)


def file_record(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024**2),b''):digest.update(block)
    return dict(bytes=path.stat().st_size,sha256=digest.hexdigest())


def inventory(root):
    root=Path(root)
    need(not root.is_symlink() and not root.is_junction(),'runtime_capsule_reparse_root')
    root=root.resolve(strict=True);need(root.is_dir(),'runtime_capsule_directory_required')
    result={};folded=set()
    for path in sorted(root.rglob('*')):
        need(not path.is_symlink() and not path.is_junction(),'runtime_capsule_reparse_member')
        if path.is_file():
            name=path.relative_to(root).as_posix()
            need(name.casefold() not in folded,'runtime_capsule_case_collision');folded.add(name.casefold())
            result[name]=file_record(path)
        else:need(path.is_dir(),'runtime_capsule_special_member')
    return result


def select(before,policy,copies):
    need(policy==POLICY and type(policy['schema_version']) is int and
        type(policy['maximum_total_runtime_copy_bytes']) is int and
        all(type(policy[k]) is bool for k in ('all_other_files_and_relative_paths_preserved',
            'model_execution_allowed','native_loaded_file_capture_still_required')),'runtime_capsule_exact_exclusion_policy')
    need(type(copies) is int and 1<=copies<=11,'runtime_capsule_copy_count')
    selected={k:v for k,v in before.items() if Path(k).suffix.lower() not in policy['excluded_extensions']}
    need(set(policy['required_files'])<=set(selected),'runtime_capsule_required_execution_files')
    need(copies*sum(v['bytes'] for v in selected.values())<=policy['maximum_total_runtime_copy_bytes'],
         'runtime_capsule_declared_copy_capacity')
    return selected


def create(source,destination,evidence,data,policy,copies):
    source=Path(source);destination=Path(destination);evidence=Path(evidence);data=Path(data).resolve(strict=True)
    need(all(not p.is_symlink() and not p.is_junction() for p in (source,destination,evidence)),
         'runtime_capsule_reparse_root')
    source=source.resolve(strict=True);destination=destination.resolve();evidence=evidence.resolve()
    need(source.is_relative_to(data/'Runtime') and destination.is_relative_to(data/'Runtime') and
        evidence.is_relative_to(data/'Experiments') and destination!=source and
        not destination.is_relative_to(source) and not source.is_relative_to(destination),
        'runtime_capsule_owned_separate_paths')
    need(not destination.exists() and not evidence.exists(),'runtime_capsule_fresh_output_required')
    before=inventory(source);selected=select(before,policy,copies)
    destination.mkdir(parents=True)
    for name in selected:
        path=destination/name;path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source/name,path)
    actual=inventory(destination)
    need(actual==selected and inventory(source)==before,'runtime_capsule_copy_or_parent_changed')
    value=dict(kind='axone_execution_runtime_capsule',schema_version=1,preparation_complete=True,
        source_directory=str(source),execution_directory=str(destination),policy=policy,copies=copies,
        source_inventory=before,execution_inventory=actual,excluded_files={k:v for k,v in before.items() if k not in actual},
        source_bytes=sum(v['bytes'] for v in before.values()),execution_bytes=sum(v['bytes'] for v in actual.values()),
        total_execution_copy_bytes=copies*sum(v['bytes'] for v in actual.values()),
        parent_unchanged_after_copy=True,model_executed=False,cpp_compiled=False,
        native_loaded_file_capture_still_required=True,producer_sha256=file_record(Path(__file__))['sha256'])
    evidence.parent.mkdir(parents=True,exist_ok=True)
    with evidence.open('x',encoding='utf-8') as stream:stream.write(json.dumps(value,indent=2,allow_nan=False)+'\n')
    return value


def verify(evidence,data):
    data=Path(data).resolve(strict=True);evidence=Path(evidence).resolve(strict=True)
    need(evidence.is_relative_to(data/'Experiments'),'runtime_capsule_evidence_scope')
    value=json.loads(evidence.read_bytes());need(value['kind']=='axone_execution_runtime_capsule' and
        value['preparation_complete'] is True and value['model_executed'] is False,'runtime_capsule_evidence_kind')
    source=Path(value['source_directory']);destination=Path(value['execution_directory'])
    need(source.resolve(strict=True).is_relative_to(data/'Runtime') and destination.resolve(strict=True).is_relative_to(data/'Runtime'),
         'runtime_capsule_evidence_directories')
    before=inventory(source);actual=inventory(destination);expected=select(before,value['policy'],value['copies'])
    need(before==value['source_inventory'] and actual==expected==value['execution_inventory'] and
        value['excluded_files']=={k:v for k,v in before.items() if k not in actual},'runtime_capsule_inventory_changed')
    need(value['source_bytes']==sum(v['bytes'] for v in before.values()) and
        value['execution_bytes']==sum(v['bytes'] for v in actual.values()) and
        value['total_execution_copy_bytes']==value['copies']*value['execution_bytes'] and
        value['parent_unchanged_after_copy'] is True and value['cpp_compiled'] is False and
        value['native_loaded_file_capture_still_required'] is True,'runtime_capsule_size_or_scope_changed')
    need(file_record(Path(__file__))['sha256']==value['producer_sha256'],'runtime_capsule_producer_changed')
    return value


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('create','verify'))
    for n in ('data-root','evidence'):p.add_argument('--'+n,type=Path,required=True)
    for n in ('source-runtime','execution-runtime','policy'):p.add_argument('--'+n,type=Path)
    p.add_argument('--copies',type=int,default=11);a=p.parse_args()
    need(socket.gethostname().upper()=='AQUA3060','runtime_capsule_server15_required')
    data=a.data_root.resolve(strict=True);marker=json.loads((data/'archive.root.json').read_bytes())
    serial=ctypes.c_uint32();filesystem=ctypes.create_unicode_buffer(32)
    query=ctypes.WinDLL('kernel32',use_last_error=True).GetVolumeInformationW
    query.argtypes=[ctypes.c_wchar_p,ctypes.c_wchar_p,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_uint32),ctypes.c_wchar_p,ctypes.c_uint32]
    query.restype=ctypes.c_int
    need(query(str(data.anchor),None,0,ctypes.byref(serial),None,None,filesystem,32),'runtime_capsule_volume_query')
    need(marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017' and
        format(serial.value,'08X')=='CC129017' and filesystem.value=='NTFS','runtime_capsule_data_volume_changed')
    if a.action=='create':
        need(a.source_runtime is not None and a.execution_runtime is not None and a.policy is not None,'runtime_capsule_creation_arguments')
        value=create(a.source_runtime,a.execution_runtime,a.evidence,data,json.loads(a.policy.read_bytes()),a.copies)
    else:value=verify(a.evidence,data)
    print(json.dumps({k:value[k] for k in ('preparation_complete','source_bytes','execution_bytes','total_execution_copy_bytes','model_executed')}))
    return 0
if __name__=='__main__':raise SystemExit(main())
