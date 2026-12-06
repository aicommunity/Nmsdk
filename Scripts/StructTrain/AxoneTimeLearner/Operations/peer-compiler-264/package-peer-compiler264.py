"""Package exact compiler and headers for an isolated source-only peer check."""
import hashlib,json,os,shutil,socket,subprocess,sys,tarfile,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\0b08cc3c')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=C/'peer-compiler264-package-owner-01';PACKAGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Toolkits\peer-compiler264-01')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']

def worker(config):
    state=dict(kind='axone_portable_compiler_package',complete=False,finished=False,models_executed=False,compiler_executed=False)
    dest=Path.cwd()/'verification.json';save(dest,state)
    try:
        assert not PACKAGE.exists();PACKAGE.mkdir(parents=True);stage=PACKAGE/'toolkit';stage.mkdir()
        protocol=json.loads(git(CACHE/'Bin','show',config['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-peer-portable-compiler-source-v1.json'))
        assert protocol['compiler_only']and not protocol['runtime_execution_allowed']and protocol['source_projection_files']==607
        msvc=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807')
        kits=Path(r'C:\Program Files (x86)\Windows Kits\10\Include\10.0.22621.0')
        roots=[('compiler/bin',msvc/'bin/Hostx64/x64'),('compiler/include',msvc/'include'),('compiler/atlmfc',msvc/'ATLMFC/include'),
            ('compiler/vsinclude',Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\VS\include')),
            ('winsdk/ucrt',kits/'ucrt'),('winsdk/um',kits/'um'),('winsdk/shared',kits/'shared'),('winsdk/winrt',kits/'winrt'),
            ('winsdk/cppwinrt',kits/'cppwinrt'),('winsdk/netfx',Path(r'C:\Program Files (x86)\Windows Kits\NETFXSDK\4.8\Include\um')),
            ('qt/include',Path(r'C:\Qt\5.15.2\msvc2019_64\include')),('qt/mkspecs',Path(r'C:\Qt\5.15.2\msvc2019_64\mkspecs')),
            ('deps/include',Path(r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests\x64-windows\include'))]
        scopes=['Rdk/Core','Rdk/ThirdParty','Rdk/Deploy/Include','Libraries/Rdk-BasicLib/Core','Libraries/Rdk-CvBasicLib/Core',
            'Libraries/Rdk-HardwareLib/Core','Libraries/Nmsdk-MotionControlLib/Core']
        roots.extend(('sdk/'+n,BASE/n)for n in scopes)
        autogen=Path(r'C:\Projects\nmsdk-axone-builds\feb4102c-arbor-local-sequence-release-01\Libraries\Nmsdk-PulseLib\Nmsdk-PulseLib.core_autogen\include')
        if autogen.is_dir():roots.append(('autogen/pulse',autogen))
        rows=[];names=set();total=0
        def copy(source,target):
            nonlocal total
            assert source.is_file()and not source.is_symlink()and not source.is_junction()
            name=target.relative_to(stage).as_posix();assert name.casefold()not in names;names.add(name.casefold())
            r=record(source);total+=r['bytes'];assert total<=protocol['package_maximum_bytes']and len(rows)<protocol['package_maximum_files']
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target);assert record(target)==r
            rows.append(dict(path=name,**r))
        for prefix,source in roots:
            assert source.is_dir()and not source.is_junction()and not source.is_symlink()
            (stage/prefix).mkdir(parents=True,exist_ok=True)
            for path in sorted(source.rglob('*')):
                assert not path.is_junction()and not path.is_symlink()
                if path.is_file():copy(path,stage/prefix/path.relative_to(source))
        declared=read(C/'private-peers259-source-qualification-02/source-files.json');assert len(declared)==607
        source=C/'private-peers259-source-qualification-02/source'
        for row in declared:
            path=source/row['path'];assert record(path)=={k:row[k]for k in('bytes','sha256')};copy(path,stage/'sdk'/row['path'])
        for path in (DATA/'Runtime/1d437b4b-axone-admission-release-01').iterdir():
            if path.is_file()and path.suffix.lower()=='.dll'and path.name.lower().startswith(('msvcp','vcruntime','concrt')):
                target=stage/'compiler/bin'/path.name
                if target.exists():assert record(path)==record(target)
                else:copy(path,target)
        syntax=read(DATA/'Reviews/private-peers259-syntax-02/syntax.json');command=syntax['commands'][3]
        assert command['workspace_path']=='Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp'and command['returncode']==0
        assert record(stage/'compiler/bin/cl.exe')==protocol['compiler_record']
        mappings=[(str(source),'sdk'),(str(BASE),'sdk'),(r'C:\Qt\5.15.2\msvc2019_64','qt'),
            (r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests\x64-windows','deps'),(str(autogen),'autogen/pulse')]
        manifest=dict(kind='axone_exact_portable_source_compiler',schema_version=1,producer_commit=config['producer_commit'],
            protocol=protocol,source_roots=[dict(target=p,source=str(s))for p,s in roots],files=rows,total_bytes=total,
            mappings=mappings,original_arguments=command['arguments'],source_record=command['source'],
            include_order=['compiler/include','compiler/atlmfc','compiler/vsinclude','winsdk/ucrt','winsdk/um','winsdk/shared','winsdk/winrt','winsdk/cppwinrt','winsdk/netfx'])
        save(PACKAGE/'manifest.json',manifest)
        with tarfile.open(PACKAGE/'toolkit.tar','w|',format=tarfile.PAX_FORMAT)as archive:archive.add(stage,arcname='toolkit')
        pointer=dict(kind='axone_exact_portable_source_compiler_pointer',complete=True,producer_commit=config['producer_commit'],
            manifest=record(PACKAGE/'manifest.json'),archive=record(PACKAGE/'toolkit.tar'),files=len(rows),total_bytes=total,
            models_executed=False,compiler_executed=False)
        save(PACKAGE/'package.json',pointer);state.update(complete=True,package=pointer,package_directory=str(PACKAGE))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(dest,state);return 0 if state['complete']else 1

def main():
    config=read(C/'peer-compiler264-package-source-01/source.json');own=Path(__file__);assert record(own)==config['entry_record']
    if sys.argv[1:]==['--worker']:return worker(config)
    assert not sys.argv[1:]
    for package,repo in((config['root_pack'],CACHE),(config['bin_pack'],CACHE/'Bin')):
        path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
    assert own.read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',config['producer_commit']+':'+config['workspace_path'])
    assert not OUT.exists();OUT.mkdir();state=dict(kind='axone_portable_compiler_package_owner',complete=False,finished=False,models_executed=False,compiler_executed=False)
    save(OUT/'result.json',state)
    try:
        review=DATA/'Reviews/peer-compiler264-package-01'
        with OwnedWorker(python=sys.executable,entry=own,arguments=['--worker'],output=review,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=3600)as w:job=w.wait()
        state['owned_job']=job;save(OUT/'result.json',state);assert natural(job)
        proof=read(review/'verification.json');assert proof['finished']and proof['complete'];state.update(complete=True,package=proof['package'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
