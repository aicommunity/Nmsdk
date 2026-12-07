"""Portable artifact staging for the first exact startup17; no model entry point."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re

ROOT='d23db61ea8a51d341b88c1be1fb756560437b141'
PULSE='20ba64b25c398c3c7c57d77d3eebcd8b6073463e'
BIN='512fd6363bc836cc16e9f70622ac94797b93913f'
RECIPE_SHA='e77bf44204848f04013ffaec05e03baf1343ae44fd9e27027d7c927b366ee276'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
MAX_BYTES=2*1024**3
MAX_MEMBERS=150000
MAX_MEMBER_LENGTH=1024
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
RUNTIME=Path(r'C:\Projects\nmsdk-axone-runtimes\d23db61e-startup17-n14-01')
PACKAGE=Path(r'C:\Projects\nmsdk-axone-startup17-310-01')
PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
FILES=(PREFIX+'portable_startup17.py',
       PREFIX+'Operations/portable-startup17-310/stage-node-startup17-310.py')


def need(condition, reason):
    if not condition:raise ValueError('portable_startup17_'+reason)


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
    need(type(value) is dict and value.get('kind')=='axone_portable_startup17_bundle' and
         type(value.get('schema_version')) is int and value.get('schema_version')==1,'kind')
    need(value.get('compiled_root')==ROOT and value.get('compiled_pulse')==PULSE and value.get('compiled_bin')==BIN,'compiled_origin')
    need(value.get('source_CPP_namespace_files')==615 and value.get('linked_required_inventory')==306 and
         value.get('targeted_count')==17 and value.get('original_recipe_record')==dict(bytes=9559,sha256=RECIPE_SHA),'scope')
    need(value.get('source_target_path')==str(SDK) and value.get('runtime_target_path')==str(RUNTIME) and
         value.get('package_target_path')==str(PACKAGE),'destinations')
    need(value.get('models_executed') is False and value.get('runtime_execution_allowed') is False and
         value.get('full_P8_accepted') is False and value.get('native17_started') is False,'staging_only')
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
