"""Run one real /Zs check with an exact private compiler/header copy on .8."""
import ctypes,hashlib,json,os,re,shutil,socket,subprocess,sys,tarfile,time,traceback
from pathlib import Path,PurePosixPath
assert socket.gethostname().upper()=='MINIPC';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
OUT=C/'peer-compiler264-owner-01';REVIEW=C/'peer-compiler264-syntax-01'
DEST=Path(r'C:\Projects\nmsdk-axone-tools\portable-msvc1440-264-01');TOOL=DEST/'toolkit'
SHARE=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Toolkits\peer-compiler264-01')
sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def verify_files(m):
    for r in m['files']:assert record(TOOL/r['path'])=={k:r[k]for k in('bytes','sha256')}
def memory():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    m=Memory();m.length=ctypes.sizeof(m);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(m)):raise ctypes.WinError(ctypes.get_last_error())
    return int(m.available_physical)

def worker(config):
    log=Path.cwd();state=dict(kind='axone_peer_actual_portable_msvc_syntax',finished=False,complete=False,models_executed=False,
        full_SDK_compiled=False,object_files_emitted=False,compiler_dll_census_captured=False)
    save(log/'syntax.json',state)
    try:
        m=read(DEST/'manifest.json');p=m['protocol'];compiler=TOOL/'compiler/bin/cl.exe'
        assert record(compiler)==p['compiler_record'];args=[]
        mappings=sorted(m['mappings'],key=lambda r:len(r[0]),reverse=True)
        for value in m['original_arguments']:
            for old,new in mappings:
                target=TOOL/new;value=value.replace(old,str(target)).replace(old.replace('\\','/'),target.as_posix())
            for found in re.finditer(r'[A-Za-z]:[\\/]',value):
                suffix=value[found.start():].replace('/','\\').lower()
                assert suffix.startswith(str(TOOL).lower()+'\\'),'compiler_argument_escaped_private_tree'
            assert not value.startswith('@')and value.lower()not in('/c','-c','/link','/ld','/e','/ep','/p')
            assert not value.lower().startswith(('/fo','/fd','/fp','/yc','/yu'))
            args.append(value)
        source=TOOL/'sdk/Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp'
        assert '/Zs'in args and(str(source)in args or source.as_posix()in args)and record(source)=={k:m['source_record'][k]for k in('bytes','sha256')}
        env=dict(os.environ)
        for name in list(env):
            if name.upper()in('CL','_CL_','INCLUDE','LIB','LIBPATH','LINK','_LINK_','VCTOOLSINSTALLDIR','VCTOOLSVERSION','WINDOWSSDKVERSION','WINDOWSSDKDIR','VCINSTALLDIR','VSINSTALLDIR'):
                env.pop(name)
        env['INCLUDE']=';'.join(str(TOOL/n)for n in m['include_order'])
        env['PATH']=str(compiler.parent)+';'+str(Path(env['SystemRoot'])/'System32')+';'+env['SystemRoot']
        assert memory()>=p['minimum_available_physical_bytes'];verify_files(m)
        state.update(compiler=dict(path=str(compiler),**record(compiler)),source=dict(path=str(source),**record(source)),arguments=args,
            include=env['INCLUDE'],source_root=p['accepted_CPP_root'],pulse_commit=p['accepted_pulse_commit']);save(log/'syntax.json',state)
        api=_Windows()
        with(log/'compiler.stdout.log').open('xb')as stdout,(log/'compiler.stderr.log').open('xb')as stderr:
            child=subprocess.Popen([str(compiler),*args],cwd=log,env=env,stdout=stdout,stderr=stderr,creationflags=0x08000000)
            identity=api.identity(int(child._handle));assert os.path.samefile(identity['executable'],compiler)
            state['actual_compiler_process']=dict(pid=child.pid,**identity);save(log/'syntax.json',state)
            state['returncode']=child.wait(timeout=3300);save(log/'syntax.json',state)
        assert state['returncode']==0
        assert not any(p.suffix.lower()in('.obj','.exe','.pdb')for p in log.rglob('*')if p.is_file())
        verify_files(m);state.update(complete=True,private_toolkit_unchanged=True,syntax_translation_units_checked=1)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(log/'syntax.json',state);return 0 if state['complete']else 1

def main():
    config=read(C/'peer-compiler264-source-01/source.json');own=Path(__file__);assert record(own)==config['entry_record']
    if sys.argv[1:]==['--worker']:return worker(config)
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_peer_private_compiler_source_owner',complete=False,finished=False,models_executed=False,
        existing_dendritic_files_changed=False,global_toolsets_changed=False,full_SDK_compiled=False,phase='reading_real_session_share')
    def update():save(OUT/'result.json',state)
    update()
    try:
        assert record(SHARE/'package.json')==config['package_pointer_record'];pointer=read(SHARE/'package.json')
        assert pointer['complete']and pointer['producer_commit']==config['producer_commit']and not pointer['compiler_executed']
        assert shutil.disk_usage('C:/').free>=16*1024**3+pointer['archive']['bytes']and not DEST.exists()
        DEST.mkdir();shutil.copy2(SHARE/'manifest.json',DEST/'manifest.json');assert record(DEST/'manifest.json')==pointer['manifest']
        m=read(DEST/'manifest.json');p=m['protocol']
        assert p['compiler_only']and not p['runtime_execution_allowed']and p['target_node']=='MINIPC'
        assert p['compiler_version']=='14.40.33807'and p['windows_sdk_version']=='10.0.22621.0'
        assert pointer['files']==len(m['files'])<=p['package_maximum_files']and pointer['total_bytes']==m['total_bytes']<=p['package_maximum_bytes']
        archive=DEST/'transport.tar';shutil.copy2(SHARE/'toolkit.tar',archive);assert record(archive)==pointer['archive']
        state.update(phase='extracting_verified_private_toolkit',package=pointer);update()
        expected={r['path']:r for r in m['files']};assert len(expected)==len({n.casefold()for n in expected})==len(m['files'])
        seen=set();total=0
        with tarfile.open(archive,'r|')as stream:
            for member in stream:
                path=PurePosixPath(member.name)
                assert not path.is_absolute()and path.parts[0]=='toolkit'and'..'not in path.parts and'\\'not in member.name and':'not in member.name
                assert member.isfile()or member.isdir()
                target=DEST/Path(*path.parts);assert target.resolve().is_relative_to(DEST.resolve())
                if member.isdir():target.mkdir(parents=True,exist_ok=True);continue
                name=PurePosixPath(*path.parts[1:]).as_posix();assert name in expected and name not in seen;seen.add(name)
                assert member.size==expected[name]['bytes'];total+=member.size;assert total<=p['package_maximum_bytes']
                target.parent.mkdir(parents=True,exist_ok=True)
                with stream.extractfile(member)as src,target.open('xb')as dst:shutil.copyfileobj(src,dst)
        assert seen==set(expected)and total==m['total_bytes'];verify_files(m)
        state.update(phase='one_real_source_translation_unit_syntax',files_verified=len(seen),available_memory_before=memory());update()
        assert state['available_memory_before']>=p['minimum_available_physical_bytes']
        with OwnedWorker(python=sys.executable,entry=own,arguments=['--worker'],output=REVIEW,memory_bytes=p['maximum_memory_bytes'],
            maximum_processes=p['maximum_processes'],maximum_wall_seconds=p['maximum_wall_seconds'])as w:job=w.wait()
        state['owned_job']=job;update();syntax=read(REVIEW/'syntax.json');state['syntax']=syntax;update()
        assert natural(job)and syntax['finished']and syntax['complete']and syntax['syntax_translation_units_checked']==1
        state.update(complete=True,phase='compiler_only_accepted_no_physical_or_full_build_admission')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
