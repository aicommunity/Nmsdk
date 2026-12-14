"""Qualify registered Python supervision with the unchanged compiled M4 control.

The compiled SDK and auxiliary Python source export are different roles.
No frozen SDK file or old runtime manifest is replaced.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback

SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
ROOT='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77'
BACKEND='4d30731e0f7e4f5f4c51d5c3a0eaa3cf62ae7c7a0a6042725010ff849e5f0c97'
TEST='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def write(path,value):
    with Path(path).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2);stream.write('\n')


def registered_python(source,commit):
    names=subprocess.check_output([str(GIT),'-C',str(CACHE),'ls-tree','-r','--name-only',commit,'Scripts'],creationflags=0x08000000).decode().splitlines()
    names=sorted(n for n in names if n.endswith('.py'))
    actual=sorted(p.relative_to(source).as_posix() for p in (source/'Scripts').rglob('*.py'))
    need(actual==names,'capture_backend_auxiliary_python_namespace')
    request=''.join(commit+':'+n+'\n' for n in names).encode()
    packed=subprocess.check_output([str(GIT),'-C',str(CACHE),'cat-file','--batch'],input=request,creationflags=0x08000000)
    rows=[];position=0
    for name in names:
        end=packed.index(b'\n',position);header=packed[position:end].split()
        need(len(header)==3 and header[1]==b'blob','capture_backend_auxiliary_git_blob')
        length=int(header[2]);raw=packed[end+1:end+1+length];position=end+length+2
        physical=(source/name).read_bytes()
        need(physical.replace(b'\r\n',b'\n')==raw.replace(b'\r\n',b'\n'),
            'capture_backend_auxiliary_source_not_published:'+name)
        rows.append(dict(workspace_path=name,bytes=len(physical),sha256=hashlib.sha256(physical).hexdigest(),
            git_blob_bytes=len(raw),git_blob_sha256=hashlib.sha256(raw).hexdigest(),
            canonical_lf_equal=True))
    need(position==len(packed),'capture_backend_auxiliary_git_batch')
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True)
    p.add_argument('--attempt-id',required=True);p.add_argument('--native-group-ticket',type=Path)
    p.add_argument('--group-contract',type=Path);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','capture_backend_control_server15')
    group_mode=a.native_group_ticket is not None
    need(group_mode==(a.group_contract is not None),'capture_backend_control_group_arguments')
    group_ids=['capture-backend-m4-parallel-191-p'+str(i).zfill(2)+'-01' for i in range(10)]
    need(a.attempt_id in group_ids if group_mode else a.attempt_id in
        ('capture-backend-m4-single-191-01','capture-backend-m4-single-191-02'),
        'capture_backend_control_finite_case')
    sys.dont_write_bytecode=True;source=Path(__file__).resolve().parents[3]
    os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    registration=registered_python(source,a.producer_root)
    # This explicit source export owns Python supervision. SDK owns C++/data.
    sys.path.insert(0,str(source))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.TimeLearner import windows_process
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory,admit
    need(Path(windows_process.__file__).resolve()==source/'Scripts/StructTrain/TimeLearner/windows_process.py' and
        record(windows_process.__file__)['sha256']==BACKEND,'capture_backend_actual_registered_module')
    path=source/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
    spec=importlib.util.spec_from_file_location('capture_backend_control_seal',path);seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    data,_,_=seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    output=data/'NativeChecks'/a.attempt_id;runtime=data/'Runtime'/a.attempt_id
    need(not output.exists() and (runtime.exists() if group_mode else not runtime.exists()),
        'capture_backend_control_no_model_retry');output.mkdir()
    result=dict(kind='axone_server15_native_gate',schema_version=1,source_commit=ROOT,complete=False,native_checks_passed=False,
        expected_cases=1,selected_test_id=TEST,scientific_verdict=None,
        execution_scope='registered_capture_backend_m4_control_v1',auxiliary_supervision_root=a.producer_root,
        models_requested=True,scientific_matrix_executed=False)
    try:
        closure=source_closure(SDK);need(closure['root']['head']==ROOT,'capture_backend_compiled_sdk_changed')
        transport_path=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\2afbe214-01\transport.json');transport=read(transport_path)
        inherited=read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json'))
        need(record(transport_path)['sha256']==inherited['runtime_transport_sha256'] and
            closure==inherited['compiled_source_closure'],'capture_backend_compiled_origin_binding')
        template=Path(transport['source_runtime']);before=inventory(template)
        need(before==transport['files'] and shutil.disk_usage(data).free>=64*1024**3,'capture_backend_control_runtime_preflight')
        if not group_mode:shutil.copytree(template,runtime)
        need(inventory(runtime)==before,'capture_backend_private_runtime_copy')
        group_admission=None
        def admitted():
            return admit(a.native_group_ticket.resolve(strict=True),source_root=SDK,source_root_commit=ROOT,data_root=data,
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',runtime=runtime,
                protocol=SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P5-local-m4-observer-control-v3.json',
                selected_test_id=TEST,output=output,memory_bytes=1024**3,wall_seconds=1800)
        if group_mode:
            contract=read(a.group_contract)
            need(contract['kind']=='axone_registered_capture_group_contract' and contract['compiled_root_commit']==ROOT and
                contract['producer_root']==a.producer_root and contract['backend_sha256']==BACKEND and
                contract['attempt_ids']==group_ids,'capture_backend_group_contract')
            group_admission=admitted();write(output/'native-group-admission-before.json',group_admission)
            directory=a.native_group_ticket.resolve(strict=True).parent;case=group_admission['case_id']
            write(directory/('ready-'+case+'.json'),dict(group_id=group_admission['group_id'],case_id=case,
                worker_binding=group_admission['worker_binding']))
            deadline=time.monotonic()+300
            while not (directory/'release.json').exists():
                need(time.monotonic()<deadline,'capture_backend_group_barrier_timeout');time.sleep(.05)
            release=read(directory/'release.json')
            need(release['group_id']==group_admission['group_id'] and release['case_ids']==['p'+str(i).zfill(2) for i in range(10)] and
                admitted()==group_admission,'capture_backend_group_release_changed')
        compiler_transport=read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Tools\compiler-2afbe214-01\transport.json'))
        compiler=Path(compiler_transport['compiler_origin']['path'])
        need(file_record(compiler)==compiler_transport['compiler_origin'],'capture_backend_compiler_origin')
        backend=file_record(Path(windows_process.__file__))
        flags=dict(inherited['build_flags'],role='registered_capture_backend_m4_control_v1',windows_backend_sha256=BACKEND)
        manifest=dict(schema_version=2,windows_source_root=str(SDK),source_closure=closure,
            executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
            compiler=file_record(compiler),resolved_libraries=[file_record(runtime/n) for n in before if n.lower().endswith('.dll')],
            loaded_process_files=None,windows_backend=backend,source_git=file_record(GIT),build_flags=flags,
            compiled_origin_build_flags=inherited['build_flags'],compiled_on='AQUA3060',
            auxiliary_supervision=dict(root_commit=a.producer_root,source_export=str(source),python_records=registration,
                compiled_sdk_modified=False,old_backend_claimed_as_executed=False),
            loader_environment=dict(PATH=';'.join((str(runtime),str(GIT.parent),r'C:\Windows\System32')),QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(output/'runtime.json',manifest);write(output/'runtime-files-before.json',before)
        write(output/'source-protocol.json',dict(kind='axone_local_m4_observer_control_contract',schema_version=1,
            protocol_id='P5-local-m4-observer-control-v3',expected_test_ids=[TEST],
            execution_scope='registered_capture_backend_m4_control_v1',compiled_root_commit=ROOT,
            auxiliary_supervision_root=a.producer_root,python_records=registration,
            purpose='Engineering qualification of capture I/O; no primary scientific matrix condition'))
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(output/'runtime.json'),
            source_root=str(SDK),expected_test_ids=[TEST],maximum_wall_seconds=1800,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=1024**3,maximum_processes=8),
            worker_lock=group_admission['slot_lock'] if group_mode else str(data/'Locks/native-worker.lock'),artifact_directories={})
        write(output/'gate-specification.json',specification);cancel=output/'resource-cancel.json';last_scan=None
        def monitor(sample):
            nonlocal last_scan
            now=time.monotonic()
            if last_scan is not None and now-last_scan<1:return
            last_scan=now;total=logs=0
            for path in output.rglob('*'):
                try:
                    if not path.is_file():continue
                    size=path.stat().st_size
                except FileNotFoundError:continue
                total+=size
                if path.suffix=='.log':logs+=size
            if (total>=62*1024**2 or logs>=1024**2 or shutil.disk_usage(data).free<64*1024**3) and not cancel.exists():
                write(cancel,dict(reason='capture_backend_control_resource_limit',sample=sample))
        gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=monitor,cancel_file=cancel)
        if group_mode:
            checked=admitted();need(checked==group_admission,'capture_backend_group_live_admission_changed')
            write(output/'native-group-admission-after.json',checked)
        need(source_closure(SDK)==closure and inventory(runtime)==before and registered_python(source,a.producer_root)==registration,
            'capture_backend_control_source_or_runtime_changed')
        write(output/'runtime-files-after.json',inventory(runtime))
        result.update(complete=True,gate=gate,native_checks_passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed',
            runtime_fingerprint=manifest['runtime_fingerprint'],auxiliary_supervision_registration_checked_before_after=True)
    except Exception:result['error']=traceback.format_exc()
    write(output/'result.json',result);print(json.dumps(result));return 0 if result['native_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
