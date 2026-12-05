"""Compile the new recorder with real MSVC /Zs, retaining auxiliary identities."""
import ctypes as C,hashlib,importlib.util,json,os,socket,subprocess,sys,time,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'retained-main227-source-01'
BUILD=Path(r'C:\Projects\nmsdk-axone-builds\b80d969b-main-peer-host-release-01')
out=CTL/'retained-main227-syntax-01';assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
state=dict(kind='axone_retained_main_msvc_syntax_check',finished=False,complete=False,models_executed=False,
    full_sdk_compiled=False,auxiliaries=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save();handles={};job_handle=None
try:
    qualified=read(CTL/'retained-main227-source-qualification-01/result.json');assert qualified['complete']and qualified['tests_passed']==9
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
    manifest=read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['workspace_path']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
    unit='Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
    raw=(SOURCE/unit).read_bytes()
    for line in (b'#include "../Support/AxoneRetainedMainEvaluation.inc"\n',b'#include "../Support/AxoneRetainedEvaluationChecks.inc"\n'):
        assert raw.count(line)==1;raw=raw.replace(line,b'')
    assert raw==(SDK/unit).read_bytes().replace(b'\r\n',b'\n'),'existing_canonical_translation_unit_changed'
    helper=load('retained_msvc_arguments',SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15MainPeerHostBuild.py')
    commands=json.loads(subprocess.check_output([r'C:\Qt\Tools\Ninja\ninja.exe','-t','compdb'],cwd=BUILD,creationflags=0x08000000))
    row=next(r for r in commands if Path(r['file']).resolve()==(SDK/unit).resolve());argv=helper.arguments(row['command'])
    compiler=Path(argv[0]).resolve(strict=True)
    assert compiler==Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
    args=[];skip=False
    for arg in argv[1:]:
        if skip:skip=False;continue
        low=arg.lower();assert not arg.startswith('@')
        if low in('/fo','/fd','/fp'):skip=True;continue
        if low.startswith(('/fo','/fd','/fp'))or low in('/c','-c','/fs','/showincludes'):continue
        args.append(str(SOURCE/unit) if Path(arg).as_posix().lower()==(SDK/unit).as_posix().lower()else arg)
    assert not skip and str(SOURCE/unit)in args
    args += ['/I'+str(SDK/'Tests/Integration/Libraries'),'/I'+str(SDK/'Tests/Integration/Support'),'/Zs']
    rsp=out/'syntax.rsp';rsp.write_text(subprocess.list2cmdline(args)+'\n',encoding='utf-8')
    cmd=out/'syntax.cmd';cmd.write_text('@echo off\ncall "C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\VC\\Auxiliary\\Build\\vcvarsall.bat" x64 -vcvars_ver=14.40.33807 >nul\nif errorlevel 1 exit /b %errorlevel%\n"'+str(compiler)+'" @"'+str(rsp)+'"\nexit /b %errorlevel%\n')
    entry=out/'compiler-entry.py';entry.write_text('import json,os,subprocess\nfrom pathlib import Path\np=subprocess.run([os.environ["COMSPEC"],"/d","/c",'+repr(str(cmd))+'],cwd='+repr(str(out))+',creationflags=0x08000000)\nPath('+repr(str(out/'compiler-result.json'))+').write_text(json.dumps({"compiler_returncode":p.returncode}))\nraise SystemExit(p.returncode)\n')
    api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
    open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
    open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
    image=compiler.with_name('vctip.exe').resolve(strict=True);image_sha=sha(image)
    review=DATA/'Reviews/retained-main227-syntax-01'
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=review,memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=1800)as worker:
        owned=read(review/'owned-process.json');job_handle=open_job(4,False,owned['job_name']);assert job_handle
        while True:
            for pid in api.pids(job_handle):
                process=open_process(0x101000,False,pid)
                if not process:continue
                keep=False
                try:
                    identity=api.identity(process);key=(pid,identity['creation_filetime'])
                    if key in handles or Path(identity['executable']).resolve()!=image:continue
                    belongs=api.W.BOOL();api.check(api.in_job(process,job_handle,C.byref(belongs)));assert belongs.value
                    handles[key]=process;keep=True;state['auxiliaries'].append(dict(pid=pid,**identity,job_membership_verified=True));save()
                except OSError:pass
                finally:
                    if not keep:api.close(process)
            job=worker.poll()
            if job is not None:break
            time.sleep(.25)
    state['owned_worker']=job;save();assert job['all_processes_closed']and job['validity']=='valid'and job['returncode']==0
    assert read(out/'compiler-result.json')['compiler_returncode']==0 and not api.pids(job_handle)
    for row in state['auxiliaries']:
        handle=handles[(row['pid'],row['creation_filetime'])];assert not api.running(handle)
        times=[api.W.FILETIME()for _ in range(4)];api.check(api.process_times(handle,*[C.byref(t)for t in times]))
        values={name:str((int(t.dwHighDateTime)<<32)|int(t.dwLowDateTime))for name,t in zip(('creation_filetime','exit_filetime','kernel_time_100ns','user_time_100ns'),times)}
        assert values['creation_filetime']==row['creation_filetime'];row['same_handle_exit_times']=values
    if job['execution']!='completed' or job['descendants_terminated']:
        assert job['execution']=='descendants_remaining' and job['descendants_at_main_exit']and job['job_pids_after_main_signal']==job['descendants_at_main_exit']
        for pid in job['descendants_at_main_exit']:
            rows=[r for r in state['auxiliaries']if r['pid']==pid];assert len(rows)==1
            assert int(rows[0]['same_handle_exit_times']['exit_filetime'])>int(job['process_times']['exit_filetime'])
        state['original_auxiliary_cleanup_failure_preserved']=True
    assert sha(image)==image_sha and source_closure(SDK)==before
    state.update(complete=True,compiler_returncode=0,compiler=dict(path=str(compiler),sha256=sha(compiler)),
        existing_translation_unit_body_unchanged=True,source_manifest_sha256=sha(SOURCE/'source.json'))
except Exception:state['error']=traceback.format_exc()
finally:
    for handle in handles.values():api.close(handle)
    if job_handle:api.close(job_handle)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
