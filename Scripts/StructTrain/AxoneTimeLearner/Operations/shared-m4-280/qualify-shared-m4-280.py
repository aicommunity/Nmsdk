"""Bound the complete Git projection, source generation and one /Zs compile."""
import ast,hashlib,importlib.util,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
OWN=C/'shared-m4-280-source-03';OUT=C/'shared-m4-280-source-qualification-03'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def worker():
    assert not OUT.exists();OUT.mkdir();state=dict(kind='axone_shared_m4_source_qualification',finished=False,complete=False,models_executed=False,new_physical_tests_executed=0,full_SDK_compiled=False)
    def update():save(OUT/'result.json',state)
    update()
    try:
        m=read(OWN/'source.json');before={str(p):source_closure(p)for p in(SDK,ACTIVE)}
        for package in m['packs']:
            path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
            with path.open('rb')as f:done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'rev-parse',m['root_commit']+':Libraries/Nmsdk-PulseLib').decode().strip()==m['pulse_commit']=='67de11685dbbdbf6da35a5507b976c165af7474a'
        source=OUT/'source';files=[]
        for repo,commit,prefix,dest in((CACHE,m['root_commit'],'Tests/Integration',source),(CACHE/'Libraries/Nmsdk-PulseLib',m['pulse_commit'],'Core',source/'Libraries/Nmsdk-PulseLib')):
            entries=[]
            for entry in git(repo,'ls-tree','-r','-z',commit,'--',prefix).split(b'\0'):
                if not entry:continue
                meta,name=entry.split(b'\t',1);mode,kind,oid=meta.decode().split();name=name.decode();assert kind=='blob'and mode in('100644','100755')
                entries.append((oid,name))
            raw=subprocess.run([str(GIT),'-C',str(repo),'cat-file','--batch'],input=('\n'.join(oid for oid,_ in entries)+'\n').encode(),capture_output=True,creationflags=0x08000000)
            assert raw.returncode==0 and len(raw.stdout)<=128*1024**2;offset=0
            for oid,name in entries:
                end=raw.stdout.index(b'\n',offset);head=raw.stdout[offset:end].decode().split();assert head[:2]==[oid,'blob'];size=int(head[2]);offset=end+1
                blob=raw.stdout[offset:offset+size];offset+=size;assert raw.stdout[offset:offset+1]==b'\n';offset+=1
                assert hashlib.sha1(b'blob '+str(size).encode()+b'\0'+blob).hexdigest()==oid
                path=dest/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob);files.append(dict(workspace_path=path.relative_to(source).as_posix(),blob=oid,**record(path)))
            assert offset==len(raw.stdout)
        assert len(files)==614;cpp_files=list(files)
        for row in m['files']:
            blob=git(CACHE,'show',m['root_commit']+':'+row['workspace_path']);ast.parse(blob)
            path=source/row['workspace_path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob);assert record(path)=={k:row[k]for k in('bytes','sha256')}
            files.append(dict(workspace_path=row['workspace_path'],**record(path)))
        row=next(r for r in m['files']if Path(r['workspace_path']).name==Path(__file__).name);assert record(__file__)=={k:row[k]for k in('bytes','sha256')}
        unit='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp';old=(SDK/unit).read_bytes().replace(b'\r\n',b'\n');new=(source/unit).read_bytes()
        for added in(b'#include "TimeLearner/AxoneNativeModelBuilder.h"\n',b'#include "TimeLearner/AxoneNodeStorageProfile.h"\n',b'#include "TimeLearner/AxoneReceiverEdit.h"\n',b'#include "../Support/AxoneArborSharedM4Checks.inc"\n'):
            assert new.count(added)==1;new=new.replace(added,b'')
        assert new==old,'old_native_declarations_changed'
        cmake='Tests/Integration/Libraries/CMakeLists.txt';old_cmake=(SDK/cmake).read_bytes().replace(b'\r\n',b'\n')
        marker=b'set_source_files_properties(Test_PulseLib_AxoneCommonInputCorpus.cpp Test_PulseLib_AxoneCanonicalStudy.cpp\n'
        assert old_cmake.count(marker)==1 and (source/cmake).read_bytes()==old_cmake.replace(marker,marker+b'    Test_PulseLib_AxoneNativeProbe.cpp\n')
        for item in cpp_files:
            name=item['workspace_path']
            if name in(unit,'Tests/Integration/Support/AxoneArborSharedM4Checks.inc',cmake):continue
            actual=(SDK/name).read_bytes();published=(source/name).read_bytes()
            # Compare binary fixtures verbatim. Checkout EOL conversion is
            # permitted only for files Git's usual NUL probe treats as text.
            assert published==actual or (b'\0'not in actual[:8000]and published==actual.replace(b'\r\n',b'\n')),'unchanged_physical_scope:'+name
        for span in(25,50,100,200,480):
            name=f'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/span{span}_f20000.json'
            blob=git(CACHE/'Bin','show',m['bin_commit']+':'+name[4:]);path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob);files.append(dict(workspace_path=name,**record(path)))
        save(OUT/'source-files.json',files);sys.path[:0]=[str(source/'Scripts/StructTrain/AxoneTimeLearner')]
        import shared_m4_physical_source as generator
        generated=generator.files(lambda n:(source/n).read_bytes());assert generated==generator.files(lambda n:(source/n).read_bytes())and len(generated)==81
        for name,blob in generated.items():path=OUT/'published'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob)
        state.update(root_commit=m['root_commit'],pulse_commit=m['pulse_commit'],input_bin_commit=m['bin_commit'],cpp_namespace_files=614,new_native_cases_declared=80,
            production_Core_unchanged=True,prior_native_declarations_unchanged=True,phase='source_checks_and_single_changed_test_unit');update()
        operations=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/shared-m4-280'
        prior=C/'shared-m4-280-source-qualification-02';previous=read(prior/'result.json')
        checks_path=DATA/'Reviews/shared-m4-280-source-checks-02/checks.json';checks=read(checks_path);job=previous['test_owned_job']
        assert previous['finished']and not previous['complete']and natural(job)and checks['complete']and checks['tests_run']==14
        selected=['Scripts/StructTrain/AxoneTimeLearner/shared_m4_physical_source.py','Scripts/StructTrain/AxoneTimeLearner/test_shared_m4_physical_source.py',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/shared-m4-280/check-shared-m4-280.py']+[f'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/span{s}_f20000.json'for s in(25,50,100,200,480)]
        old_inputs={r['workspace_path']:r for r in read(prior/'source-files.json')}
        for name in selected:
            ref={k:old_inputs[name][k]for k in('bytes','sha256')};assert record(source/name)==record(prior/'source'/name)==ref
        state.update(test_owned_job=job,checks=checks,source14_repeated=False,source14_inputs_unchanged=True,
            source14_evidence=[dict(path=str(p),**record(p))for p in(prior/'result.json',prior/'source-files.json',checks_path,checks_path.with_name('result.json'))]);update()
        assert memory()['available_physical_bytes']>=8*1024**3 and shutil.disk_usage(DATA).free>=64*1024**3
        with OwnedWorker(python=sys.executable,entry=operations/'compile-shared-m4-280.py',arguments=['--source',str(source)],output=DATA/'Reviews/shared-m4-280-syntax-03',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600)as owned:job=owned.wait()
        state['syntax_owned_job']=job;update();syntax=read(DATA/'Reviews/shared-m4-280-syntax-03/syntax.json');state['syntax']=syntax;update()
        assert natural(job)and syntax['complete']and syntax['returncode']==0
        assert all(source_closure(p)==before[str(p)]for p in(SDK,ACTIVE))and all(record(source/r['workspace_path'])=={k:r[k]for k in('bytes','sha256')}for r in files)
        state.update(complete=True,source_tests_passed=14,actual_translation_units_syntax_checked=1,compiled_SDKs_unchanged=True,source_projection_unchanged=True,
            generated_files=81,generated_index=dict(path=str(OUT/'published'/generator.OUTPUT/'index.json'),**record(OUT/'published'/generator.OUTPUT/'index.json')),
            phase='source_and_configs_accepted_new_runtime_and_physical_M4_execution_still_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];m=read(OWN/'source.json');row=next(r for r in m['files']if Path(r['workspace_path']).name==Path(__file__).name);assert record(__file__)=={k:row[k]for k in('bytes','sha256')}
    out=C/'shared-m4-280-source-owner-03';assert not out.exists();out.mkdir();state=dict(kind='axone_shared_m4_bounded_source_owner',finished=False,complete=False,models_executed=False);save(out/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=DATA/'Reviews/shared-m4-280-source-owner-03',memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=4800)as owned:job=owned.wait()
        state['owned_job']=job;save(out/'result.json',state);proof=read(OUT/'result.json');state['qualification']=proof;assert natural(job)and proof['finished']and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
