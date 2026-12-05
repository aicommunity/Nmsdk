"""MSVC /Zs on two exact SDK files in a retained real Ninja context.

This emits no executable and makes no runtime or full-build admission claim.
"""
import argparse,ctypes,hashlib,json,os,socket,subprocess,sys,traceback
from ctypes import wintypes
from pathlib import Path

CTL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
CONTEXT=CTL/'arbor-compiler-context-221-01/result.json'
FILES=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTraining.cpp',
       'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp',
       'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborManagedSequence.cpp',
       'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.cpp',
       'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborLocalSequence.cpp',
       'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp']

def record(path):
    raw=Path(path).read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def argv(command):
    shell=ctypes.WinDLL('shell32',use_last_error=True);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    parse=shell.CommandLineToArgvW;parse.argtypes=[wintypes.LPCWSTR,ctypes.POINTER(ctypes.c_int)];parse.restype=ctypes.POINTER(wintypes.LPWSTR)
    free=kernel.LocalFree;free.argtypes=[ctypes.c_void_p];free.restype=ctypes.c_void_p
    count=ctypes.c_int();pointer=parse(command,ctypes.byref(count));assert pointer
    try:return [pointer[i]for i in range(count.value)]
    finally:free(ctypes.cast(pointer,ctypes.c_void_p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert os.name=='nt' and socket.gethostname().upper()=='AQUA3060'
    source=a.source_root.resolve(strict=True);out=a.output.resolve()
    assert source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-sdks')) and out.is_relative_to(CTL) and not out.exists()
    out.mkdir(parents=True);os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    raw=subprocess.check_output([GIT,'-C',str(source),'show',a.root_commit+':Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name],creationflags=0x08000000)
    assert raw==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    state=dict(kind='axone_arbor_msvc_syntax_preflight',root_commit=a.root_commit,finished=False,complete=False,
        scope='Syntax only; no object emission, linking, runtime or full-build acceptance',commands=[],
        models_executed=False,native_tests_executed=False,full_sdk_compiled=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        before=source_closure(source);assert before['root']['head']==a.root_commit
        context=json.loads(CONTEXT.read_bytes());old=Path(context['source_root']).resolve(strict=True)
        assert context['complete'] and not context['compiler_executed'] and not context['models_executed']
        assert context['context_root']=='feb4102c24bcf19c7a0c8f394fa6ccb074c4a3f7'
        old_before=source_closure(old);assert old_before['root']['head']==context['context_root']
        assert all(before[k]==v for k,v in old_before.items()if k not in ('root','Bin','Libraries/Nmsdk-PulseLib'))
        assert record(context['cache']['path'])==context['cache'] and [r['workspace_path']for r in context['commands']]==FILES
        state.update(source_before=before,context_source_before=old_before,context_record=record(CONTEXT));save()
        compiler=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe').resolve(strict=True)
        vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat')
        assert vcvars.is_file()
        for i,row in enumerate(context['commands']):
            original=argv(row['command']);assert Path(original[0]).resolve(strict=True)==compiler
            assert Path(row['directory']).resolve()==Path(context['build_root']).resolve()
            assert Path(row['file']).resolve()==(old/row['workspace_path']).resolve()
            adapted=[];skip=False
            for value in original[1:]:
                if skip:skip=False;continue
                low=value.lower()
                assert not value.startswith('@') and not low.startswith(('/yc','/yu','/fa','/fr'))
                if low in ('/fo','/fd','/fp'):skip=True;continue
                if low.startswith(('/fo','/fd','/fp')) or low in ('/c','-c','/fs','/showincludes'):continue
                assert low not in ('/link','/ld','/e','/ep','/p')
                value=value.replace(str(old),str(source)).replace(old.as_posix(),source.as_posix())
                adapted.append(value)
            assert not skip and any(Path(v).resolve()==(source/row['workspace_path']).resolve() for v in adapted if v.lower().endswith('.cpp'))
            adapted.append('/Zs');response=out/('syntax-'+str(i)+'.rsp')
            response.write_text(subprocess.list2cmdline(adapted)+'\n',encoding='utf-8')
            wrapper=out/('syntax-'+str(i)+'.cmd')
            wrapper.write_bytes(('@echo off\r\ncall "'+str(vcvars)+'" x64 -vcvars_ver=14.40.33807 >nul\r\n'
                'if errorlevel 1 exit /b %errorlevel%\r\n"'+str(compiler)+'" @"'+str(response)+'"\r\nexit /b %errorlevel%\r\n').encode())
            with (out/('syntax-'+str(i)+'.stdout.log')).open('xb') as stdout,(out/('syntax-'+str(i)+'.stderr.log')).open('xb') as stderr:
                process=subprocess.run([os.environ['COMSPEC'],'/d','/c',str(wrapper)],cwd=out,stdout=stdout,stderr=stderr,creationflags=0x08000000)
            state['commands'].append(dict(workspace_path=row['workspace_path'],source=record(source/row['workspace_path']),
                original_command_sha256=hashlib.sha256(row['command'].encode()).hexdigest(),adapted_arguments=adapted,
                response=record(response),wrapper=record(wrapper),returncode=process.returncode));save()
            assert process.returncode==0,'actual_msvc_syntax_failure:'+row['workspace_path']
        assert source_closure(source)==before and source_closure(old)==old_before
        assert record(context['cache']['path'])==context['cache']
        assert not any(p.suffix.lower()in('.obj','.exe','.pdb')for p in out.rglob('*')if p.is_file())
        state.update(complete=True,source_unchanged=True,context_source_unchanged=True,object_files_emitted_in_output=False,
            syntax_files_checked=len(FILES),compiler=record(compiler))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())
