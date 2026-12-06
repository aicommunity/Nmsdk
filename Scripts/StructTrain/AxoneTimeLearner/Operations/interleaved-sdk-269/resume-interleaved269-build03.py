"""Admit the retained exact SDK with correct EOL handling, then its first compiler."""
import ast,ctypes,hashlib,json,os,re,shutil,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
OWN=C/'interleaved-sdk269-source-03';OUT=C/'interleaved-sdk269-build-owner-03'
ROOT='732244a2a3cb8c120225db88d2a6e19ebfb1a3d7';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\732244a2')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
CPP='Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp'
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def references():return {name:source_closure(Path(r'C:\Projects\nmsdk-axone-sdks')/name)for name in('ce7def2e','1d437b4b','b80d969b')}
def audit_worker():
    state=dict(kind='axone_interleaved195_retained_SDK_admission',complete=False,finished=False,models_executed=False,clone_repeated=False,compiler_executed=False)
    target=Path.cwd()/'verification.json'
    try:
        config=read(OWN/'source.json');before=source_closure(SDK);ref=references()
        assert before['root']['head']==ROOT and all(row['status']==''and ('recorded_gitlink'not in row or row['head']==row['recorded_gitlink'])for row in before.values())
        previous=read(C/'interleaved-sdk269-build-owner-02/result.json')
        denied=read(DATA/'Reviews/interleaved-sdk269-preparation-02/verification.json')
        assert previous['finished']and previous['complete']is False and previous['preparation_owned_job']['all_processes_closed']
        assert denied['finished']and denied['complete']is False and 'verify_scopes'in denied['error']and 'AssertionError'in denied['error']
        initializer=read(DATA/'Reviews/prepare-axone-admission-732244a2-01/result.json')
        initialized=read(DATA/'Setup/prepare-axone-admission-732244a2-01/initialization.json')
        assert natural(initializer)and initialized['completed']and initialized['root_commit']==ROOT
        calls=0
        for row in config['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k]for k in('bytes','sha256')}
            published=git(CACHE,'show',config['producer_root']+':'+row['workspace_path']);assert path.read_bytes().replace(b'\r\n',b'\n')==published
            if path.suffix=='.py':
                tree=ast.parse(published,filename=row['workspace_path'])
                for node in ast.walk(tree):
                    if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id=='OwnedWorker':
                        keywords={k.arg:k.value for k in node.keywords};assert 1<=ast.literal_eval(keywords['maximum_processes'])<=64;calls+=1
            else:
                assert path.suffix=='.ps1'
                code="$tokens=$null;$errors=$null;$null=[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$tokens,[ref]$errors);if($errors.Count){$errors|ForEach-Object {$_.Message};exit 1}"
                done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000);assert done.returncode==0
        assert calls==3
        prior=read(DATA/'Reviews/interleaved267-finite-01/verification.json');assert prior['complete']and prior['source_files_verified']==610 and prior['actual_translation_units_syntax_checked']==6
        old={r['path']:r for r in read(C/'interleaved267-source-qualification-02/source-files.json')};current={};endings=[];eol_blobs=0
        for repository,prefix,scope in((SDK,'','Tests/Integration'),(SDK/'Libraries/Nmsdk-PulseLib','Libraries/Nmsdk-PulseLib/','Core')):
            for entry in git(repository,'ls-tree','-r','-z','HEAD','--',scope).split(b'\0'):
                if not entry:continue
                metadata,name=entry.split(b'\t',1);mode,kind,oid=metadata.decode().split();name=name.decode()
                assert mode in('100644','100755')and kind=='blob';key=prefix+name;current[key]=oid
                raw=git(repository,'show','HEAD:'+name);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
                actual=(SDK/key).read_bytes();assert actual.replace(b'\r\n',b'\n')==raw.replace(b'\r\n',b'\n'),'checkout_not_published_source:'+key
                if b'\r\n'in raw:eol_blobs+=1
                if actual!=raw:endings.append(key)
        assert len(current)==610 and set(current)==set(old)and {key for key in current if current[key]!=old[key]['blob']}=={CPP}
        patch=read(SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-passive-boundary-v1.json')
        body=(SDK/CPP).read_bytes().replace(b'\r\n',b'\n');assert len(body)==patch['changed_CPP']['canonical_lf_bytes']and hashlib.sha256(body).hexdigest()==patch['changed_CPP']['canonical_lf_sha256']
        assert patch['candidate_pulse']==git(SDK/'Libraries/Nmsdk-PulseLib','rev-parse','HEAD').decode().strip()
        config195=read(SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-full-sdk-v1.json')
        ids=read(BASE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-private-peer-full-sdk-v1.json')['expected_test_ids']
        text=(SDK/'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc').read_text()
        new=['AxoneArborInterleavedTrainingCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)',text)]
        assert len(new)==len(set(new))==20 and len(ids)==175 and ids+new==config195['expected_test_ids']and len(set(ids+new))==195
        for row in config['missing_checkout_files']:
            assert(SDK/row['repository']/row['path']).read_bytes().replace(b'\r\n',b'\n')==git(SDK/row['repository'],'show','HEAD:'+row['path']).replace(b'\r\n',b'\n')
        assert source_closure(SDK)==before and references()==ref
        state.update(complete=True,compiled_root_commit=ROOT,metadata_producer_commit=config['producer_root'],prepared_source_closure=before,
            reference_sources=ref,source_files_verified=610,unchanged_CPP_source_files=609,pending_CPP_patch=CPP,physical_tests_declared=195,
            Git_blobs_containing_CRLF=eol_blobs,checkout_files_with_only_EOL_differences=endings,original_preparation_failure_preserved=True,
            initializer_owned_job=initializer,owned_worker_call_sites_checked=calls,full_SDK_compiled=False,physical_tests_executed=0)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(target,state);return 0 if state['complete']else 1
def available_memory():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    value=Memory();value.length=ctypes.sizeof(value);assert ctypes.WinDLL('kernel32',use_last_error=True).GlobalMemoryStatusEx(ctypes.byref(value));return int(value.available_physical)
def main():
    if sys.argv[1:]==['--audit-worker']:return audit_worker()
    assert not sys.argv[1:];config=read(OWN/'source.json');assert config['root']==ROOT
    pack=C/config['tools_pack']['name'];assert record(pack)=={k:config['tools_pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as stream:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0 and Path(__file__).read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',config['producer_root']+':'+config['entry_workspace_path'])
    assert not OUT.exists();OUT.mkdir();state=dict(kind='axone_interleaved195_retained_SDK_first_build_owner',finished=False,complete=False,models_executed=False,
        root_commit=ROOT,metadata_producer_commit=config['producer_root'],clone_repeated=False,compiler_repeated=False,compiler_jobs=1,phase='admitting_retained_SDK_without_clone')
    def update():save(OUT/'result.json',state)
    update()
    try:
        review=DATA/'Reviews/build-axone-admission-732244a2-01'
        for path in(review,DATA/'Builds/build-axone-admission-732244a2-01',DATA/'Runtime/732244a2-axone-admission-release-01',Path(r'C:\Projects\nmsdk-axone-builds\732244a2-axone-admission-release-01')):assert not path.exists(),'compiler_already_started_do_not_retry'
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--audit-worker'],output=DATA/'Reviews/interleaved-sdk269-retained-admission-03',
            memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker:job=worker.wait()
        state['admission_owned_job']=job;update();proof=read(DATA/'Reviews/interleaved-sdk269-retained-admission-03/verification.json');state['retained_SDK_admission']=proof;update()
        assert natural(job)and proof['complete']and proof['finished']
        deadline=time.monotonic()+2*86400;state['phase']='waiting_for_single_compiler_memory';update()
        while True:
            memory=available_memory();state.update(last_available_physical_bytes=memory,last_probe_unix=time.time());update()
            if memory>=10*1024**3:break
            assert time.monotonic()<deadline,'single_compiler_memory_wait_deadline';time.sleep(10)
        assert not review.exists()and shutil.disk_usage(DATA).free>=64*1024**3
        state['phase']='first_full_single_compiler_build';update()
        with OwnedWorker(python=sys.executable,entry=SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15InterleavedAdmissionBuild269.py',
            arguments=['--root-commit',ROOT,'--output',str(OUT/'build-controller')],output=review,
            memory_bytes=6*1024**3,maximum_processes=64,maximum_wall_seconds=21600)as worker:job=worker.wait()
        state['build_owned_job']=job;update();assert job['all_processes_closed']
        built=read(OUT/'build-controller/result.json');state['full_build_result']=built;state['reference_sources_after_build']=references();update()
        assert state['reference_sources_after_build']==proof['reference_sources']and natural(job)and built['complete']and built['actual_interleaved_translation_unit_compiled']
        state.update(complete=True,phase='runtime195_and_one_plus_ten_admission_still_required',full_P8_accepted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
