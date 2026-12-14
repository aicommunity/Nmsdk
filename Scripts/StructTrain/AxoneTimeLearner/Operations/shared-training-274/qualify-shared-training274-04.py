"""Bounded full Git-source projection and two actual C++ checks, without models."""
import ast,ctypes,hashlib,json,os,re,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\732244a2');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');OWN=C/'shared-training274-source-04';OUT=C/'shared-training274-source-qualification-04'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def worker():
    state=dict(kind='axone_shared-training274_source_qualification',finished=False,complete=False,models_executed=False,new_physical_tests_executed=0,
        full_SDK_compiled=False,source_projection_is_not_SDK=True)
    def update():save(OUT/'qualification.json',state)
    update()
    try:
        config=read(OWN/'source.json');before=source_closure(SDK);active_before=source_closure(ACTIVE)
        failed=read(C/'shared-training274-source-qualification-01/result.json')
        previous=read(DATA/'Reviews/shared-training274-syntax-02/syntax.json')
        closed=read(DATA/'Reviews/shared-training274-syntax-02/result.json')
        assert failed['finished']and not failed['complete']and failed['owned_job']['all_processes_closed']
        assert previous['finished']and previous['complete']and len(previous['commands'])==2 and all(r['returncode']==0 for r in previous['commands'])
        assert closed['all_processes_closed']
        test_failure=read(DATA/'Reviews/shared-training274-syntax-03/syntax.json')
        assert test_failure['finished']and not test_failure['complete']and [r['returncode']for r in test_failure['commands']]==[0,2]
        assert read(DATA/'Reviews/shared-training274-syntax-03/result.json')['all_processes_closed']
        state.update(original_compiler_failure_preserved=True,previous_two_units_compiled=True,
            recheck_reason='Separated gtest EXPECT_THROW expansions onto distinct lines after actual C2362; no model replay.')
        for row in config['packs']:
            path=C/row['name'];assert record(path)=={k:row[k]for k in('bytes','sha256')}
            with path.open('rb')as stream:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0,done.stderr.decode(errors='replace')
        for row in config['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k]for k in('bytes','sha256')};ast.parse(path.read_bytes(),filename=row['workspace_path'])
            assert path.read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',config['root_commit']+':'+row['workspace_path'])
        assert git(CACHE,'rev-parse',config['root_commit']+':Libraries/Nmsdk-PulseLib').decode().strip()==config['pulse_commit']
        source=OUT/'source';assert not source.exists();source.mkdir();files=[]
        for repo,commit,prefix,dest in((CACHE,config['root_commit'],'Tests/Integration',source),
            (CACHE/'Libraries/Nmsdk-PulseLib',config['pulse_commit'],'Core',source/'Libraries/Nmsdk-PulseLib')):
            entries=[]
            for entry in git(repo,'ls-tree','-r','-z',commit,'--',prefix).split(b'\0'):
                if not entry:continue
                metadata,name=entry.split(b'\t',1);mode,kind,oid=metadata.decode().split();name=name.decode()
                assert mode in('100644','100755')and kind=='blob'and name.startswith(prefix+'/')and'..'not in name.split('/')
                entries.append((oid,name))
            done=subprocess.run([str(GIT),'-C',str(repo),'cat-file','--batch'],input=('\n'.join(oid for oid,_ in entries)+'\n').encode(),capture_output=True,creationflags=0x08000000)
            assert done.returncode==0 and len(done.stdout)<=128*1024**2;offset=0
            for oid,name in entries:
                end=done.stdout.index(b'\n',offset);header=done.stdout[offset:end].decode().split();assert header[:2]==[oid,'blob']
                size=int(header[2]);offset=end+1;raw=done.stdout[offset:offset+size];offset+=size
                assert done.stdout[offset:offset+1]==b'\n';offset+=1
                assert hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==oid
                path=dest/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
                files.append(dict(path=path.relative_to(source).as_posix(),blob=oid,**record(path)))
            assert offset==len(done.stdout)
        assert len(files)==config['source_namespace_files'];save(OUT/'source-files.json',files)
        raw=git(CACHE/'Bin','show',config['bin_commit']+':'+config['protocol_path']);protocol=json.loads(raw)
        assert protocol['kind']=='axone_shared_training_source_protocol'and protocol['runtime_execution_allowed']is False
        assert protocol['actual_translation_units_syntax_required']==2 and protocol['full_P8_completed']is False
        for row in protocol['source_records']:
            body=(source/row['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            assert dict(canonical_lf_bytes=len(body),canonical_lf_sha256=hashlib.sha256(body).hexdigest())=={k:row[k]for k in('canonical_lf_bytes','canonical_lf_sha256')}
        testfile=source/'Tests/Integration/Support/AxoneArborSharedTrainingChecks.inc'
        ids=['AxoneArborSharedTrainingCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborSharedTrainingCheck,\s*(\w+)\)',testfile.read_text())]
        assert len(ids)==len(set(ids))==21 and ids==protocol['physical_tests_declared']
        unit=(source/'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp').read_text()
        assert '#include "../Support/AxoneArborSharedTrainingChecks.inc"'in unit
        all_ids=set()
        for file in(source/'Tests/Integration').rglob('*'):
            if file.is_file()and file.suffix in('.cpp','.inc'):
                all_ids.update(suite+'.'+name for suite,name in re.findall(r'TEST(?:_F|_P)?\(\s*(\w+)\s*,\s*(\w+)\s*\)',file.read_bytes().decode('ascii',errors='ignore')))
        prior=json.loads(git(CACHE/'Bin','show',config['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-foundations-732244a2-v1.json'))
        assert len(prior['expected_test_ids'])==195 and set(prior['expected_test_ids'])<=all_ids
        state.update(root_commit=config['root_commit'],pulse_commit=config['pulse_commit'],bin_commit=config['bin_commit'],source_files_verified=len(files),
            new_physical_tests_declared=21,prior_physical_tests_retained=195,phase='two_actual_translation_units_syntax');update()
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
                ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
        memory=Memory();memory.length=ctypes.sizeof(memory)
        assert ctypes.WinDLL('kernel32',use_last_error=True).GlobalMemoryStatusEx(ctypes.byref(memory))and memory.available_physical>=8*1024**3
        assert shutil.disk_usage(DATA).free>=64*1024**3
        with OwnedWorker(python=sys.executable,entry=OWN/'compile-shared-training274-04.py',arguments=[],output=DATA/'Reviews/shared-training274-syntax-04',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600)as worker_job:job=worker_job.wait()
        state['syntax_owned_job']=job;update();syntax=read(DATA/'Reviews/shared-training274-syntax-04/syntax.json');state['syntax_result']=syntax;update()
        assert syntax['complete']and syntax['syntax_files_checked']==2 and len(syntax['commands'])==2 and all(r['returncode']==0 for r in syntax['commands'])
        assert natural(job)and source_closure(SDK)==before and source_closure(ACTIVE)==active_before
        assert all(record(source/row['path'])=={k:row[k]for k in('bytes','sha256')}for row in files)
        state.update(complete=True,actual_translation_units_syntax_checked=2,frozen_SDKs_unchanged=True,source_projection_unchanged=True,
            phase='full_new_SDK_and_real216_physical_tests_still_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_shared-training274_bounded_source_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=DATA/'Reviews/shared-training274-source-envelope-04',
            memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=4200)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(OUT/'qualification.json');state['qualification']=proof
        assert natural(job)and proof['complete']and proof['finished'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
