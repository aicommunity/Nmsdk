"""Finite readback of completed244 outputs; never rebuild or execute a model."""
import hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70');ROOT='3cafcc704788a8d29f092c2e701ffaea7d4c82a4'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')

def worker():
    out=Path.cwd();state=dict(kind='axone_P7_completed244_artifact_readback',finished=False,complete=False,models_executed=False,
        build_repeated=False,compiler_or_probe_executed=False,original_build_owner_promoted=False,
        full_runtime_or_one_plus_ten_accepted=False,P7_scientific_admitted=False)
    save(out/'result.json',state)
    try:
        owner=CTL/'p7-sdk244-build-owner-01/result.json';o=read(owner);job=o['build_owned_job']
        controller=owner.parent/'build-controller/result.json';c=read(controller)
        build=DATA/'Builds/build-retained-p7-3cafcc70-01/build-result.json';b=read(build)
        observer=CTL/'p7-build244-auxiliary-observer-01/result.json';watch=read(observer)
        assert o['finished']is True and o['complete']is False and o['root_commit']==ROOT and 'AssertionError'in o['error']
        assert c['finished']is True and c['complete']is True and c['models_executed']is False and c['root_commit']==ROOT
        assert c['full_sdk_compiled']is True and c['actual_P7_translation_unit_compiled']is True and c['build_profile_returncode']==0
        before=source_closure(SDK);assert before==c['source_before']==c['source_after']and all(v['status']==''for v in before.values())
        assert b['completed']is True and b['error']is None and all(b[k]==0 for k in('configure_exit','build_exit','deployment_exit'))
        target='Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneCanonicalStudy.cpp.obj'
        assert b['preflight_exits']==[dict(target=target,exit_code=0)]
        assert job['job_name']==r'Local\AxoneWorker-d7cbe4b0-04fd-465e-bb2c-e10eb90c3221'
        assert job['process_times']['creation_filetime']=='134409911997855095'
        assert job['all_processes_closed']is True and job['validity']=='valid'and job['returncode']==0 and job['execution']=='descendants_remaining'
        assert job['descendants_terminated']is True and job['job_pids_after_main_signal']==job['descendants_at_main_exit']==[3796]
        assert watch['finished']is True and watch['complete']is True and watch['processes_stopped']is False and watch['job_limits_changed']is False
        assert watch['build_owned_job_result']==job and watch['observed_job']['job_name']==job['job_name']
        assert watch['observed_job']['creation_filetime']==job['process_times']['creation_filetime']
        rows=[r for r in watch['auxiliaries']if r['pid']==3796];assert len(rows)==1;aux=rows[0]
        image=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\vctip.exe')
        assert aux['executable']==str(image)and aux['creation_filetime']=='134409953766861812'
        assert aux['job_membership_verified']is True and aux['query_handle_retained']is True
        assert aux['image_record']==dict(path=str(image),**record(image))
        assert aux['same_handle_exit_times']['creation_filetime']==aux['creation_filetime']
        assert int(aux['same_handle_exit_times']['exit_filetime'])>int(job['process_times']['exit_filetime'])
        runtime=Path(c['runtime_root']);build_root=Path(c['build_root'])
        assert runtime==DATA/'Runtime/3cafcc70-retained-p7-release-01'and build_root==Path(r'C:\Projects\nmsdk-axone-builds\3cafcc70-retained-p7-release-01')
        inventory={p.relative_to(runtime).as_posix():record(p)for p in runtime.rglob('*')if p.is_file()}
        assert all(name in inventory for name in('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe','Qt5Core.dll','qt.conf'))
        assert record(runtime/'Qt5Core.dll')==record(Path(r'C:\Qt\5.15.2\msvc2019_64\bin\Qt5Core.dll'))
        object_file=build_root/target;assert object_file.stat().st_size>0
        source=SDK/'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',str(SDK),'show',ROOT+':Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'],creationflags=0x08000000)
        assert source.read_bytes().replace(b'\r\n',b'\n')==published
        evidence={str(p):record(p)for p in(owner,controller,build,observer,object_file,source,build_root/'CMakeCache.txt')}
        save(out/'runtime-files.json',inventory)
        assert source_closure(SDK)==before and inventory=={p.relative_to(runtime).as_posix():record(p)for p in runtime.rglob('*')if p.is_file()}
        assert evidence=={p:record(Path(p))for p in evidence}
        state.update(complete=True,compiled_root_commit=ROOT,full_sdk_compiled=True,actual_P7_translation_unit_compiled=True,
            original_244_failure_preserved=True,forced_auxiliary_identity=aux,original_build_owned_job=job,
            source_and_runtime_unchanged=True,runtime_file_count=len(inventory),runtime_inventory_record=record(out/'runtime-files.json'),evidence=evidence,
            scope='Completed configure, exact object, link and deployment only; runtime execution and current source still need acceptance')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1

def main():
    config=read(CTL/'p7-artifact252-source-01/source.json');own=Path(__file__);assert record(own)==config['entry_record']
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    pack=CTL/config['pack']['name'];assert record(pack)=={k:config['pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner','index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    raw=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',config['producer_source_commit']+':'+config['workspace_path']],creationflags=0x08000000)
    assert own.read_bytes().replace(b'\r\n',b'\n')==raw
    out=CTL/'p7-sdk244-completed-artifact252-owner-01';assert not out.exists();out.mkdir()
    state=dict(kind='axone_P7_completed244_artifact_readback_owner',finished=False,complete=False,models_executed=False,build_repeated=False,
        producer_source_commit=config['producer_source_commit']);save(out/'result.json',state)
    try:
        review=DATA/'Reviews/p7-sdk244-completed-artifact252-01'
        with OwnedWorker(python=sys.executable,entry=own,arguments=['--worker'],output=review,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1200)as w:job=w.wait()
        state['owned_job']=job;save(out/'result.json',state)
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
        r=read(review/'result.json');assert r['finished']is True and r['complete']is True
        state.update(complete=True,readback_record=dict(path=str(review/'result.json'),**record(review/'result.json')),
            full_runtime_or_one_plus_ten_accepted=False,P7_scientific_admitted=False,original_failed_owner_preserved=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())
