"""Portable artifact staging for the first exact readiness21; no model entry point."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re

ROOT='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
PULSE='a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4'
BIN='e079fc8d44b29ae2434548ba9eafe65a06f2b8a9'
RECIPE_SHA='0bf360db4ecfe8dcb89e31d193fd238fc85e4a33d70e51be532edcd96f0407eb'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
MAX_BYTES=2*1024**3
MAX_MEMBERS=150000
MAX_MEMBER_LENGTH=240
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
RUNTIME=Path(r'C:\Projects\nmsdk-axone-runtimes\686dbaf1-readiness21-n14-01')
PACKAGE=Path(r'C:\Projects\nmsdk-axone-readiness21-326-01')
PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
FILES=(PREFIX+'portable_readiness21.py',
       PREFIX+'Operations/portable-readiness21-326/stage-node-readiness21-326.py')


def need(condition, reason):
    if not condition:raise ValueError('portable_readiness21_'+reason)


def encoded(value):return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()


def io_path(path):
    """Use explicit extended Windows I/O without changing display/Git paths."""
    path=Path(path)
    if os.name!='nt':return path
    name=str(path.absolute())
    if name.startswith('\\\\?\\'):return Path(name)
    if name.startswith('\\\\'):return Path('\\\\?\\UNC\\'+name[2:])
    return Path('\\\\?\\'+name)


def record(path):
    path=io_path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def member(name):
    need(type(name) is str and 0<len(name)<=MAX_MEMBER_LENGTH and '\\' not in name and ':' not in name and '\0' not in name,'member_text')
    parts=name.split('/');need(len(parts)>=2 and parts[0] in ('sdk','runtime','attestation','compiler'),'member_root')
    need(all(p and len(p)<=255 and p not in ('.','..') and not p.endswith(('.', ' ')) and
        re.fullmatch(r'(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',p) is None for p in parts),'member_alias')
    need(not PurePosixPath(name).is_absolute(),'absolute_member')
    return parts[0],parts[1:]


def inventory(root):
    root=io_path(root);rows={};total=0;pending=[root]
    need(root.is_dir(),'source_directory')
    while pending:
        directory=pending.pop()
        need(not directory.is_symlink() and not directory.is_junction(),'source_reparse')
        with os.scandir(directory) as entries:
            for entry in entries:
                path=Path(entry.path)
                need(not path.is_symlink() and not path.is_junction(),'source_reparse')
                if entry.is_dir(follow_symlinks=False):
                    pending.append(path);continue
                # Missing/inaccessible entries must fail, never silently vanish
                # from an inventory because ordinary Path.is_file returned false.
                need(entry.is_file(follow_symlinks=False),'source_entry_kind')
                name=path.relative_to(root).as_posix();size=entry.stat(follow_symlinks=False).st_size
                need(len(rows)<MAX_MEMBERS and size<=MAX_BYTES-total,'source_budget')
                value=record(path);rows[name]=value;total+=value['bytes']
    return dict(sorted(rows.items()))


def functional(rows):
    return {name:row for name,row in rows.items() if '.git' not in name.split('/')}


def validate(value):
    need(type(value) is dict and value.get('kind')=='axone_portable_readiness21_bundle' and
         type(value.get('schema_version')) is int and value.get('schema_version')==1,'kind')
    need(value.get('compiled_root')==ROOT and value.get('compiled_pulse')==PULSE and value.get('compiled_bin')==BIN,'compiled_origin')
    need(value.get('source_CPP_namespace_files')==618 and value.get('linked_required_inventory')==344 and
         value.get('targeted_count')==21 and value.get('original_recipe_record')==dict(bytes=9793,sha256=RECIPE_SHA),'scope')
    need(value.get('source_target_path')==str(SDK) and value.get('runtime_target_path')==str(RUNTIME) and
         value.get('package_target_path')==str(PACKAGE),'destinations')
    need(value.get('models_executed') is False and value.get('runtime_execution_allowed') is False and
         value.get('full_P8_accepted') is False and value.get('native21_started') is False,'staging_only')
    need(re.fullmatch('[0-9a-f]{40}',value.get('producer_root','')) is not None,'producer_root')
    files=value.get('files');need(type(files) is dict and 0<len(files)<=MAX_MEMBERS,'file_inventory')
    seen=set();total=0;roots=set()
    for name,row in files.items():
        root,_=member(name);roots.add(root);need(name.casefold() not in seen,'case_alias');seen.add(name.casefold())
        need(type(row) is dict and set(row)=={'bytes','sha256'} and type(row['bytes']) is int and row['bytes']>=0 and
             re.fullmatch('[0-9a-f]{64}',row['sha256']) is not None,'file_record')
        total+=row['bytes']
    need(roots=={'sdk','runtime','attestation','compiler'} and 0<total<=MAX_BYTES and value.get('total_bytes')==total,'total')
    runtime={name[len('runtime/'):]:row for name,row in files.items() if name.startswith('runtime/')}
    need(runtime==value.get('runtime_files') and len(runtime)==value.get('runtime_file_count') and
         {'Test_PulseLib_StorageComponents.exe','NeuroModelerConsole.ini'}.issubset(runtime),'runtime_inventory')
    need('compiler/cl.exe' in files and 'attestation/runtime-template.json' in files and
         'attestation/diagnostic-contract.json' in files,'essential_files')
    need(files['attestation/diagnostic-contract.json']==value['original_recipe_record'],'recipe_record')
    return value


def destination(name):
    root,parts=member(name);base={'sdk':SDK,'runtime':RUNTIME,'compiler':PACKAGE/'compiler','attestation':PACKAGE/'attestation'}[root]
    return base.joinpath(*parts)
