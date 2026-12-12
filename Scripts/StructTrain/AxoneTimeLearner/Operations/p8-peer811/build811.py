"""Build the isolated 809 engineering target. No test binaries are started."""
import ctypes, hashlib, os, shutil, subprocess, sys, time, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer811-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_recovery_build811' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=8*support.GIB,maximum_processes=32,maximum_wall_seconds=14400) and
     not P['Native_allowed'] and P['compiler_allowed'] and P['target']=='Test_PulseLib_StorageComponents' and
     P['overrides']==dict(NMSDK_BUILD_PARALLEL_JOBS='2',VCPKG_MANIFEST_INSTALL='OFF',
                          CMAKE_AUTOGEN_PARALLEL='2'),'engineering_build_only')
ctx=support.PeerControl(811,Path(__file__),P,source_files=5)
C=support.C.parent
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SRC=C/'nmsdk-axone-sdks/p8-local810-01'
BASE=C/'nmsdk-axone-builds/686dbaf1-axone-packet-ready-release-01/CMakeCache.txt'
BUILD=C/'nmsdk-axone-builds/p8-local811-01'
RUN=D/'Runtime/p8-local811-01'
OUT=D/'Reviews/p8-build811-01'


def snapshot():
    rows=[]
    for p in SRC.rglob('*'):
        need(not p.is_symlink() and not p.is_junction(),'no_link')
        if p.is_file():
            b=p.read_bytes()
            h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            rows.append((p.relative_to(SRC).as_posix(),h))
    digest=hashlib.sha256(''.join(h+' '+p+'\n' for p,h in sorted(rows)).encode()).hexdigest()
    need(len(rows)==3912 and digest==P['namespace'],'pinned_sources')
    return digest


def cache(path):
    result={}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith(('#','//')) or '=' not in line:continue
        k,v=line.split('=',1)
        result[k.split(':')[0]]=v.replace('\\','/')
    return result


def resources():
    status=(ctypes.c_uint64*8)()
    status[0]=64
    need(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)) and
         status[2]>=12*support.GIB and all(shutil.disk_usage(p).free>=32*support.GIB for p in (C,D)),
         'free_memory_and_disk')
    return status[2]


def wait_helpers(v):
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows()
    op=ctypes.WinDLL('kernel32',use_last_error=True).OpenProcess
    op.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
    op.restype=ctypes.c_void_p
    membership=support.load('members811',OWN/'bounded_windows_job_membership.py')
    target=Path(cache(BASE)['CMAKE_CXX_COMPILER']).parent/'vctip.exe'
    console=Path(os.environ['SystemRoot'])/'System32/conhost.exe'
    def actors():
        rows=[]
        for pid in membership.members(api,None):
            handle=op(0x101000,False,pid)
            api.check(handle)
            try:
                rows.append(dict(pid=pid,**api.identity(handle),running=api.running(handle)))
            finally:api.close(handle)
        return sorted(rows,key=lambda x:x['pid'])
    def helpers(rows):
        need(any(r['pid']==os.getpid() for r in rows),'worker_job')
        return [r for r in rows if r['pid']!=os.getpid() and Path(r['executable'])!=console]
    v['controlled_retirement']=None
    for _ in range(16):
        rows=actors()
        extra=helpers(rows)
        if not extra:
            v['final_job']=rows
            return
        time.sleep(2)
    v['remaining']=rows
    need(P['own_idle_vctip_only'] and v.get('executable') and len(extra)==1 and
         Path(extra[0]['executable'])==target and v['complete'],'only_owned_vctip_after_success')
    me=next(r for r in rows if r['pid']==os.getpid())
    item,=extra
    need(int(item['creation_filetime'])>int(me['creation_filetime']),'created_during_build')
    def check():
        need(actors()==rows and support.ref(RUN/(P['target']+'.exe'))==v['executable'] and
             all(x['returncode']==0 for x in v['commands']) and len(v['commands'])==2,'stable_build')
        return dict(members=rows,executable=v['executable'],compiler_returned=True)
    check()
    fence=support.load('fence811',OWN/'windows_metadata_fence.py')
    v['controlled_retirement']=fence.fence(item['pid'],item['creation_filetime'],item['executable'],check)
    v['final_job']=actors()
    need(not helpers(v['final_job']),'no_build_workers_left')


def worker():
    v=dict(complete=False,Native_executed=False,commands=[],target=P['target'])
    try:
        own,_=ctx.declaration()
        v.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        origin=support.C/'p8-peer810-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-source810-closed/'
        for name in ('verification.json','owner.json'):
            need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt810')
        proof=support.read(origin/'verification.json')
        need(support.natural(support.read(origin/'owner.json')) and proof['complete'] and
             proof['namespace']==P['namespace'] and proof['source']==str(SRC),'source810')
        need(support.record(BASE)['sha256']==P['cache_sha256'],'original_cache')
        old=cache(BASE)
        need(all(old[k]==x for k,x in P['flags'].items()) and old['CMAKE_GENERATOR']=='Ninja','profile')
        v['ram_before']=resources()
        v['before']=snapshot()
        for p in (OUT,BUILD,RUN,OUT/'tmp'):p.mkdir(exist_ok=False)
        settings={k:old[k] for k in ('CMAKE_MAKE_PROGRAM','CMAKE_C_COMPILER','CMAKE_CXX_COMPILER',
            'CMAKE_PREFIX_PATH','Qt5_DIR','NMSDK_PYTHON','VCPKG_INSTALLED_DIR')}
        settings.update(P['flags'])
        settings.update(P['overrides'])
        settings.update(CMAKE_TOOLCHAIN_FILE=(SRC/'cmake/vcpkg_toolchain_from_env.cmake').as_posix(),
                        NMSDK_RESOURCE_ROOT=(SRC/'Bin').as_posix(),NMSDK_DEPLOY_ROOT=RUN.as_posix())
        cmake=old['CMAKE_COMMAND']
        vc=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat')
        tools=[cmake,old['CMAKE_MAKE_PROGRAM'],old['CMAKE_CXX_COMPILER'],old['CMAKE_LINKER'],vc]
        v['tools']=[support.ref(p) for p in tools]
        os.environ.update(VCPKG_ROOT=str(C/'vcpkg-5cad'),VSCMD_SKIP_SENDTELEMETRY='1',
            CMAKE_BUILD_PARALLEL_LEVEL='2',TEMP=str(OUT/'tmp'),TMP=str(OUT/'tmp'),PYTHONDONTWRITEBYTECODE='1')
        cmd=Path(os.environ['SystemRoot'])/'System32/cmd.exe'
        setup=OUT/'setup.cmd'
        setup.write_bytes(('@echo off\r\ncall "'+str(vc)+'" -vcvars_ver=14.40 >vcvars.log 2>&1\r\n'
                           'if errorlevel 1 exit /b 1\r\nset\r\n').encode('ascii'))
        raw=subprocess.check_output([str(cmd),'/d','/u','/c',str(setup)],cwd=OUT,timeout=120)
        for line in raw.decode('utf-16-le').splitlines():
            k,sep,x=line.partition('=')
            if sep and k:os.environ[k]=x
        need(Path(shutil.which('cl.exe')).samefile(old['CMAKE_CXX_COMPILER']),'exact_msvc')
        def invoke(label,args):
            log=OUT/(label+'.log')
            support.save(OUT/(label+'.json'),dict(argv=args,settings=settings))
            with log.open('xb') as f:
                result=subprocess.run(args,cwd=BUILD,stdout=f,stderr=subprocess.STDOUT,
                    creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            v['commands'].append(dict(label=label,returncode=result.returncode,log=support.ref(log)))
            need(result.returncode==0,label)
        invoke('configure',[cmake,'-S',str(SRC),'-B',str(BUILD),'-G','Ninja']+
               ['-D'+k+'='+x for k,x in settings.items()])
        current=cache(BUILD/'CMakeCache.txt')
        mismatch=[k for k,x in settings.items() if current.get(k)!=x]
        need(not mismatch,'cache_mismatch_'+str(mismatch))
        for k in ('CMAKE_COMMAND','CMAKE_LINKER','CMAKE_CXX_FLAGS_RELEASE','CMAKE_MSVC_RUNTIME_LIBRARY'):
            need(current[k]==old[k],'cache_'+k)
        v['ram_build']=resources()
        invoke('compile',[cmake,'--build',str(BUILD),'--target',P['target'],'--parallel','2'])
        v['executable']=support.ref(RUN/(P['target']+'.exe'))
        v['cache']=support.ref(BUILD/'CMakeCache.txt')
        v['after']=snapshot()
        need(support.record(BASE)['sha256']==P['cache_sha256'] and v['tools']==[support.ref(p) for p in tools],
             'originals_preserved')
        ctx.declaration()
        v['complete']=True
    except Exception:v['error']=traceback.format_exc()
    try:wait_helpers(v)
    except Exception:v.update(complete=False,helper_error=traceback.format_exc())
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
