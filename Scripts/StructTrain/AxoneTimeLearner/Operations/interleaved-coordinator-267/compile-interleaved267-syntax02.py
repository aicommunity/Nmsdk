"""Compile six real interleaved-coordinator translation units; execute no models."""
import ctypes,hashlib,importlib.util,json,os,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
OUT=CTL/'interleaved267-source-qualification-02';SOURCE=OUT/'source';LOG=Path.cwd()
sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
spec=importlib.util.spec_from_file_location('private259_compiler_argv',BASE/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
state=dict(kind='axone_interleaved267_actual_msvc_syntax',finished=False,complete=False,models_executed=False,
    native_tests_executed=False,full_sdk_compiled=False,object_files_emitted=False,commands=[],auxiliary_observations=[])
def save():(LOG/'syntax.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    context=read(CTL/'arbor-compiler-context-221-01/result.json');old=Path(context['source_root'])
    assert context['complete']and not context['models_executed']and not context['compiler_executed']
    assert context['context_root']=='feb4102c24bcf19c7a0c8f394fa6ccb074c4a3f7'
    assert record(Path(context['cache']['path']))==context['cache']
    files=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneManagedTraining.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTraining.cpp','Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp','Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp']
    compiler=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
    vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat')
    state['compiler_image_before']=record(compiler);save()
    for i,name in enumerate(files):
        template=name if not name.endswith('/AxoneArborInterleavedTraining.cpp')else'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneManagedTraining.cpp'
        rows=[r for r in context['commands']if r['workspace_path']==template]
        if rows:assert len(rows)==1;row=rows[0];old=Path(context['source_root'])
        else:
            assert template in('Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneManagedTraining.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTraining.cpp')
            build=Path(r'C:\Projects\nmsdk-axone-builds\3cafcc70-retained-p7-release-01');old=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
            target='Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/'+Path(template).name+'.obj'
            commands=subprocess.check_output([r'C:\Qt\Tools\Ninja\ninja.exe','-C',str(build),'-t','commands',target],creationflags=0x08000000).decode().splitlines()
            commands=[line for line in commands if ' -c 'in line and Path(template).name in line];assert len(commands)==1
            row=dict(workspace_path=name,command=commands[0])
        original=helper.argv(row['command']);assert Path(original[0]).resolve()==compiler.resolve()
        adapted=[];skip=False
        for value in original[1:]:
            if skip:skip=False;continue
            low=value.lower();assert not value.startswith('@')and not low.startswith(('/yc','/yu','/fa','/fr'))
            if low in('/fo','/fd','/fp'):skip=True;continue
            if low.startswith(('/fo','/fd','/fp'))or low in('/c','-c','/fs','/showincludes'):continue
            assert low not in('/link','/ld','/e','/ep','/p')
            value=value.replace(str(old),str(BASE)).replace(old.as_posix(),BASE.as_posix())
            if template!=name:value=value.replace(template,name).replace(str(Path(template)),str(Path(name)))
            for prefix in('Libraries/Nmsdk-PulseLib/Core','Tests/Integration'):
                value=value.replace(str(BASE/Path(prefix)),str(SOURCE/Path(prefix))).replace((BASE/Path(prefix)).as_posix(),(SOURCE/Path(prefix)).as_posix())
            adapted.append(value)
        assert not skip and (str(SOURCE/Path(name))in adapted or (SOURCE/Path(name)).as_posix()in adapted)
        # Full Core and Integration scopes are materialized from exact Git
        # blobs. These final fallback directories resolve external ../Rdk
        # includes through the unchanged, accepted SDK; no headers are edited.
        adapted+=['/I'+str(BASE/'Libraries/Nmsdk-PulseLib/Core'),'/I'+str(BASE/'Libraries/Nmsdk-PulseLib/Core/TimeLearner'),
            '/I'+str(BASE/'Tests/Integration/Libraries'),'/Zs']
        response=LOG/('syntax-'+str(i)+'.rsp');response.write_text(subprocess.list2cmdline(adapted)+'\n')
        wrapper=LOG/('syntax-'+str(i)+'.cmd');wrapper.write_bytes(('@echo off\r\ncall "'+str(vcvars)+'" x64 -vcvars_ver=14.40.33807 >nul\r\n'
            'if errorlevel 1 exit /b %errorlevel%\r\n"'+str(compiler)+'" @"'+str(response)+'"\r\nexit /b %errorlevel%\r\n').encode())
        with(LOG/('syntax-'+str(i)+'.stdout.log')).open('xb')as stdout,(LOG/('syntax-'+str(i)+'.stderr.log')).open('xb')as stderr:
            done=subprocess.run([os.environ['COMSPEC'],'/d','/c',str(wrapper)],cwd=LOG,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state['commands'].append(dict(workspace_path=name,source=record(SOURCE/name),returncode=done.returncode,
            original_command_sha256=hashlib.sha256(row['command'].encode()).hexdigest(),source_command_template=template,arguments=adapted));save()
        assert done.returncode==0,'actual_msvc_syntax_failure:'+name
    assert not any(p.suffix.lower()in('.obj','.exe','.pdb')for p in LOG.rglob('*')if p.is_file())
    assert record(Path(context['cache']['path']))==context['cache']
    assert record(compiler)==state['compiler_image_before']
    state.update(complete=True,syntax_files_checked=6,compiler=record(compiler),context_cache=context['cache']);save()
    # Give only this Job's compiler auxiliaries time to exit naturally. There
    # is no termination and no change to global OwnedWorker closure rules.
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
    request=read(LOG/'request.json');owned=read(LOG/'owned-process.json');assert owned['pid']==os.getpid()and request['job_name']==owned['job_name']
    job=open_job(4,False,owned['job_name']);assert job
    try:
        deadline=time.monotonic()+120
        while True:
            remaining=[pid for pid in api.pids(job)if pid!=os.getpid()]
            if not remaining or time.monotonic()>=deadline:break
            state['auxiliary_observations'].append(dict(unix=time.time(),job_member_pids=remaining));save();time.sleep(2)
        state['job_other_members_before_main_exit']=remaining
    finally:api.close(job)
except Exception:state['error']=traceback.format_exc();state['complete']=False
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
