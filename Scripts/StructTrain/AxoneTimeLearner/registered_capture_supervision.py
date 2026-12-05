"""Explicit, separately named Python supervision for an unchanged compiled SDK.

This never replaces Scripts in sys.modules or changes a frozen SDK. The
qualified TimeLearner package is imported through its own normal namespace.
Only windows_process may differ from the compiled SDK's production package.
"""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import importlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace

CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
COMPILED='11b4de07979ee7cf3f16d844e80a670a31b5f70a'
SUPERVISION='019253120a3caa3f4bfecf449b513e575c8e42b6'
BACKEND='4d30731e0f7e4f5f4c51d5c3a0eaa3cf62ae7c7a0a6042725010ff849e5f0c97'
PACKAGE='axone_capture_supervision_01925312'
PREFIX='Scripts/StructTrain/TimeLearner/'


def need(value,reason):
    if not value:raise RuntimeError(reason)

def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def published(commit,name):
    return subprocess.check_output([GIT,'-C',str(CACHE),'show',commit+':'+name],creationflags=0x08000000)


def production_records(export,source):
    """Check every importable production module and package initializer."""
    export=Path(export).resolve(strict=True);source=Path(source).resolve(strict=True)
    names=subprocess.check_output([GIT,'-C',str(CACHE),'ls-tree','-r','--name-only',SUPERVISION,PREFIX],creationflags=0x08000000).decode().splitlines()
    names=sorted(n for n in names if n.endswith('.py') and '/' not in n[len(PREFIX):])
    need(sorted(p.name for p in (export/PREFIX).glob('*.py'))==[Path(n).name for n in names],
        'registered_supervision_production_namespace_changed')
    # Scripts and StructTrain are published namespace packages. Requiring
    # invented __init__.py blobs would reject their genuine source layout.
    for name in ('Scripts/__init__.py','Scripts/StructTrain/__init__.py'):
        need(not (export/name).exists() and not (source/name).exists(),
            'registered_supervision_namespace_initializer_added')
    request=''.join(SUPERVISION+':'+n+'\n' for n in names).encode()
    batch=subprocess.check_output([GIT,'-C',str(CACHE),'cat-file','--batch'],input=request,creationflags=0x08000000)
    rows=[];position=0
    for name in names:
        end=batch.index(b'\n',position);header=batch[position:end].split()
        need(len(header)==3 and header[1]==b'blob','registered_supervision_published_blob_missing')
        size=int(header[2]);raw=batch[end+1:end+1+size];position=end+size+2
        physical=(export/name).read_bytes();original=(source/name).read_bytes()
        need(physical.replace(b'\r\n',b'\n')==raw.replace(b'\r\n',b'\n'),'registered_supervision_unpublished_module:'+name)
        if name!=PREFIX+'windows_process.py':
            need(physical.replace(b'\r\n',b'\n')==original.replace(b'\r\n',b'\n'),
                'registered_supervision_non_backend_algorithm_changed:'+name)
        else:need(record(export/name)['sha256']==BACKEND,'registered_supervision_wrong_backend')
        rows.append(dict(workspace_path=name,physical=record(export/name),
            published_git=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
            compiled_origin=record(source/name),only_line_endings_normalized_for_comparison=True))
    need(position==len(batch),'registered_supervision_git_batch_trailing_data')
    return rows


def admit(profile_path,*,source,protocol,selected_test_id,data,seal):
    profile_path=Path(profile_path).resolve(strict=True);source=Path(source).resolve(strict=True)
    need(profile_path.is_relative_to(CONTROL) and not profile_path.is_symlink() and not profile_path.is_junction(),
        'registered_supervision_profile_scope')
    before=record(profile_path);profile=read(profile_path)
    need(profile['kind']=='axone_registered_capture_supervision_profile' and profile['schema_version']==1 and
        profile['compiled_root_commit']==COMPILED and profile['supervision_root_commit']==SUPERVISION and
        profile['backend_sha256']==BACKEND and Path(profile['compiled_source_root']).resolve(strict=True)==source and
        profile['primary_training_retry_authorized'] is False,'registered_supervision_profile_identity')
    actor_root=profile['actor_root_commit'];need(re.fullmatch('[0-9a-f]{40}',actor_root),'registered_supervision_actor_commit')
    actors=[]
    for name in ('registered_capture_supervision.py','Run-Server15NativeGate.py','run_main_axone_case.py',
                 'run_main_native_group.py','main_native_group_state.py','Seal-Server15Attempt.py',
                 'prestart_training_recovery.py','prestart_group_admission.py','run_main_matrix_case.py'):
        path=Path(__file__).parent/name;raw=path.read_bytes()
        need(raw.replace(b'\r\n',b'\n')==published(actor_root,'Scripts/StructTrain/AxoneTimeLearner/'+name).replace(b'\r\n',b'\n'),
            'registered_supervision_actor_not_published:'+name)
        actors.append(dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+name,**record(path)))
    need(read(protocol)['protocol_id']=='P4-main-axone-training-v3' and selected_test_id in profile['allowed_test_ids'] and
        len(profile['allowed_test_ids'])==len(set(profile['allowed_test_ids']))==70,
        'registered_supervision_only_seventy_unstarted_p4_conditions')
    export=Path(profile['source_export']).resolve(strict=True)
    need(export.is_relative_to(CONTROL) and export.name==PACKAGE and not export.is_symlink() and not export.is_junction(),
        'registered_supervision_export_scope')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure=source_closure(source);need(closure['root']['head']==COMPILED,'registered_supervision_compiled_source_changed')
    # The unchanged old adapter does not know the new qualification role.
    # Use the separately published adapter for these new pointers only.
    adapter_spec=importlib.util.spec_from_file_location('registered_supervision_qualification_archive',
        Path(__file__).parent/'Seal-Server15Attempt.py')
    qualification_seal=importlib.util.module_from_spec(adapter_spec);adapter_spec.loader.exec_module(qualification_seal)
    parallel=Path(profile['parallel_qualification_pointer']);single=Path(profile['single_qualification_pointer'])
    for pointer in (single,parallel):
        need(pointer.resolve(strict=True).is_relative_to(data/'Seals'),'registered_supervision_qualification_scope')
        with contextlib.redirect_stdout(io.StringIO()):qualification_seal.verify(argparse.Namespace(data_root=data,
            archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=256*1024**2,maximum_files=30000))
        need(read(pointer)['status']['analysis_complete'] is True,'registered_supervision_qualification_not_accepted')
    proof=read(data/read(parallel)['attempt_relative']/'result.json')
    need(proof['kind']=='axone_capture_backend_group_analysis' and proof['analysis_complete'] is True and
        proof['parallel_workers']==10 and proof['windows']==90 and proof['samples_per_window']==30001 and
        proof['common_native_overlap_seconds']>0 and proof['actual_backend_sha256']==BACKEND and
        proof['all_native_and_outer_jobs_closed'] is True,'registered_supervision_actual_parallel_qualification')
    compiled_control=read(data/'NativeChecks/capture-backend-m4-single-191-02/runtime.json')
    need(all(closure[n]==compiled_control['source_closure'][n] for n in closure if n not in ('root','Bin')),
        'registered_supervision_production_library_sources_differ')
    cpp='Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
    need((source/cpp).read_bytes().replace(b'\r\n',b'\n')==published(proof['compiled_root_commit'],cpp).replace(b'\r\n',b'\n'),
        'registered_supervision_m4_control_cpp_changed')
    records=production_records(export,source)
    # A unique normal namespace keeps the SDK's Scripts package unchanged.
    sys.path.insert(0,str(export.parent))
    prefix=PACKAGE+'.Scripts.StructTrain.TimeLearner'
    native=importlib.import_module(prefix+'.native_gate');backend=importlib.import_module(prefix+'.windows_process')
    need(Path(backend.__file__).resolve()==export/(PREFIX+'windows_process.py') and
        record(backend.__file__)['sha256']==BACKEND,'registered_supervision_actual_backend_module')
    registration=dict(kind='axone_registered_capture_supervision_admission',schema_version=1,
        compiled_root_commit=COMPILED,supervision_root_commit=SUPERVISION,source_export=str(export),
        profile_path=str(profile_path),profile_record=before,selected_test_id=selected_test_id,
        actor_root_commit=actor_root,actor_records=actors,
        single_qualification_pointer=record(single),parallel_qualification_pointer=record(parallel),
        python_production_records=records,compiled_sdk_modified=False,old_backend_claimed_as_executed=False,
        standard_scripts_namespace_replaced=False)
    def recheck():
        need(record(profile_path)==before and source_closure(source)==closure and production_records(export,source)==records,
            'registered_supervision_changed_during_native_execution')
        need(all(record(Path(__file__).parent/Path(r['workspace_path']).name)=={k:r[k] for k in ('bytes','sha256')}
            for r in actors),'registered_supervision_actor_changed_during_native_execution')
    return SimpleNamespace(run_native_gate=native.run_native_gate,backend=backend,registration=registration,recheck=recheck)
