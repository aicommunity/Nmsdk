"""Create a distinct complete source read view; preserve SDK448 and EXE449."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
VIEW=SDK.parent/'4683d09e-p7read-01'
PAYLOAD=C/'p7-readview458-payload-01'
OUT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p7-readview458-01')
JOB=C/'p7-readview458-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MANIFEST_SHA='4c6ed07e16365f5ba9880d27eddc1c6218be5b2d54669f08a64bf3ae9650635d'


def need(condition,reason):
    if not condition:raise ValueError('P7_readview_'+reason)


def record(path,bound=1024**3):
    path=Path(path);need(path.is_file() and not path.is_symlink() and not path.is_junction() and path.stat().st_size<=bound,'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)


def read(path):
    record(path,1024**2);return json.loads(Path(path).read_bytes())


def save(path,value,bound=1024**2):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=bound,'output_bound')
    with path.open('xb') as stream:stream.write(raw)


def git(root,*args,input_bytes=None):
    value=subprocess.run([str(GIT),'-C',str(root),*args],input=input_bytes,capture_output=True,timeout=120,creationflags=0x08000000)
    need(value.returncode==0 and len(value.stdout)<=1024**2,'git_'+repr(args)+'_'+value.stderr.decode(errors='replace'))
    return value.stdout


def working_inventory(root):
    rows={};total=0
    for folder,directories,files in os.walk(root):
        directories[:]=[name for name in directories if name!='.git']
        for name in directories:
            path=Path(folder)/name;need(not path.is_symlink() and not path.is_junction(),'source_directory_reparse')
        for name in files:
            path=Path(folder)/name
            if name=='.git':continue
            key=path.relative_to(root).as_posix();value=record(path);rows[key]=value;total+=value['bytes']
            need(len(rows)<=100000 and total<=1024**3,'source_inventory_budget')
    need(len(rows)>=40000,'real_complete_source_inventory')
    return rows


def environment():
    history=read(C/'p7-history457-objects-01/history-overlay-admission.json')
    need(record(C/'p7-history457-objects-01/history-overlay-admission.json')['sha256']==
         '9cae5b41822819f9f1bd8a9c914750a26d7bb0d35ec787643ba61070e68ab5d6','accepted_git_history')
    os.environ.update(history['environment'])
    os.environ.update(GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
               original_sdk_files_modified=False,original_executable_recompiled=False,runtime_execution_authorized=False)
    try:
        environment();need(record(PAYLOAD/'source-cpp.json')['sha256']==MANIFEST_SHA,'exact_Cpp_source_packet')
        packet=read(PAYLOAD/'source-cpp.json')
        need(packet['root_commit']=='4683d09e347a2fcbfe3e8cdf60458204e24365ba' and len(packet['files'])==9,'Cpp_source_scope')
        sys.path[:0]=[str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before_closure=source_closure(SDK)
        original_runtime=read(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p7-codegen451-01\runtime.json'))
        need(before_closure==original_runtime['source_closure'],'original_eight_repositories')
        old_shallow={name:record(SDK/name/'.git/shallow',1024**2) for name in ('','Bin')}
        need(VIEW.parent==SDK.parent and VIEW!=SDK and not VIEW.exists() and
             not VIEW.is_symlink() and not VIEW.is_junction(),'fresh_distinct_read_view')
        need(shutil.disk_usage(SDK.parent).free>=5*1024**3,'source_view_disk_capacity')
        original=working_inventory(SDK);save(OUT/'original-working-inventory.json',original,32*1024**2)
        log=OUT/'copy.stdout.log';errors=OUT/'copy.stderr.log'
        with log.open('xb') as stdout,errors.open('xb') as stderr:
            copied=subprocess.run(['robocopy',str(SDK),str(VIEW),'/E','/COPY:DAT','/DCOPY:DAT','/R:0','/W:0','/NFL','/NDL','/NP'],
                stdout=stdout,stderr=stderr,timeout=900,creationflags=0x08000000)
        need(0<=copied.returncode<=7,'copy_returncode')
        need(source_closure(VIEW)==before_closure and working_inventory(VIEW)==original,'exact_independent_source_copy')
        additions=[]
        for row in packet['files']:
            name=row['workspace_path'];parts=Path(name).parts
            need(name.startswith('Tests/Integration/') and '..' not in parts and Path(row['name']).name==row['name'],'declared_Cpp_source_path')
            payload=PAYLOAD/row['name'];need(record(payload,1024**2)=={k:row[k] for k in ('bytes','sha256')},'Cpp_payload_bytes')
            raw=payload.read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            need(blob==row['blob_oid'],'original_Git_blob')
            path=VIEW/name
            if path.exists():
                need(path.read_bytes().replace(b'\r\n',b'\n')==raw,'existing_source_must_not_change')
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open('xb') as stream:stream.write(raw)
                additions.append(dict(workspace_path=name,blob_oid=blob,**record(path)))
            # Populate only the new view's object database from the original
            # content-addressed blob. The old SDK remains untouched.
            actual=git(VIEW,'hash-object','-w','--stdin',input_bytes=raw).decode().strip()
            need(actual==blob,'new_view_original_blob_identity')
        after=working_inventory(VIEW)
        need({key:after[key] for key in original}==original and set(after)==set(original)|{r['workspace_path'] for r in additions},
             'exact_source_superset_no_replacements')
        save(OUT/'read-view-working-inventory.json',after,32*1024**2)
        need(source_closure(VIEW)==before_closure,'same_eight_heads_and_clean_status')
        import robustness_native_contract as native
        import robustness_window_control as control
        missing=[name for name in native.OWN if not (VIEW/name).is_file()]
        need(not missing,'all_declared_OWN_files_present_'+repr(missing))
        recipe=read(VIEW/control.CONTRACT);plan=read(VIEW/control.PLAN)
        condition=read(VIEW/plan['condition_record']['workspace_path'])
        seal=native.h.load('P7_readview458_sealer',VIEW/native.h.SCRIPTS/'Seal-Server15Attempt.py')
        parent=control.recheck(VIEW,Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),recipe,condition,control.PREFIX+'serial_0',seal)
        need(source_closure(SDK)==before_closure and working_inventory(SDK)==original and
             {name:record(SDK/name/'.git/shallow',1024**2) for name in ('','Bin')}==old_shallow,
             'original_frozen_sdk_changed')
        receipt=dict(kind='axone_P7_distinct_complete_source_read_view',schema_version=1,
            original_source_root=str(SDK),read_view_root=str(VIEW),execution_root=packet['root_commit'],
            original_source_closure=before_closure,read_view_source_closure=source_closure(VIEW),
            original_working_inventory=dict(path=str(OUT/'original-working-inventory.json'),**record(OUT/'original-working-inventory.json')),
            read_view_working_inventory=dict(path=str(OUT/'read-view-working-inventory.json'),**record(OUT/'read-view-working-inventory.json')),
            original_files=len(original),read_view_files=len(after),additional_original_Git_sources=additions,
            all_declared_OWN_sources=len(native.OWN),native_parent_readback=parent,
            original_sdk_files_modified=False,original_executable_recompiled=False,models_executed=False,
            runtime_view_projection_still_required=True,runtime_execution_authorized=False)
        save(OUT/'read-view-admission.json',receipt)
        state.update(complete=True,admission=dict(path=str(OUT/'read-view-admission.json'),**record(OUT/'read-view-admission.json')),
                     original_files=len(original),read_view_files=len(after),additional_sources=additions,
                     all_declared_OWN_sources=len(native.OWN),full_original_native_parent_recheck_passed=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(SDK.parent/'686dbaf1'))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
                     memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:
        result=owned.wait()
    save(OUT/'owner.json',result)
    return 0 if result['returncode']==0 and result['all_processes_closed'] and not result['descendants_terminated'] else 1


if __name__=='__main__':raise SystemExit(main())
