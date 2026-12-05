"""Compile a Qt metadata reader; neither this program nor its C++ creates NModel."""
import hashlib,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');OUT=CTL/'retained-p7-parent239-cpp-qualification-01'
SRC=OUT/'source';ART=OUT/'artifacts';assert not ART.exists();ART.mkdir()
LOG=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\retained-p7-parent239-cpp-01');assert not LOG.exists();LOG.mkdir()
state=dict(kind='axone_retained_p7_parent_cpp_metadata_worker',finished=False,complete=False,models_created=0,P7_native_binding_admitted=False)
def record(path):return dict(path=str(path),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def save():(LOG/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    cache=Path(r'C:\Projects\nmsdk-axone-builds\b80d969b-main-peer-host-release-01\CMakeCache.txt');cache_record=record(cache);text=cache.read_text()
    compiler=Path(re.search(r'^CMAKE_CXX_COMPILER:STRING=(.+)$',text,re.M)[1]);qt_dir=Path(re.search(r'^Qt5Core_DIR:PATH=(.+)$',text,re.M)[1]);qt=qt_dir.parents[2]
    assert str(compiler).lower().endswith(r'msvc\14.40.33807\bin\hostx64\x64\cl.exe')and qt==Path(r'C:\Qt\5.15.2\msvc2019_64')
    vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat')
    exe=ART/'retained_p7_parent_probe.exe';obj=ART/'retained_p7_parent_probe.obj';cpp=SRC/'Tests/Integration/Support/AxoneRetainedP7ParentProbe.cpp'
    command='call "'+str(vcvars)+'" -vcvars_ver=14.40 > "'+str(LOG/'compiler-environment.log')+'" 2>&1 && where cl.exe > "'+str(LOG/'compiler-path.txt')+'" && '
    command+='"'+str(compiler)+'" /nologo /std:c++20 /EHsc /O2 /MD /DNDEBUG /DQT_CORE_LIB /DQT_NO_DEBUG '
    command+='/I"'+str(qt/'include')+'" /I"'+str(qt/'include/QtCore')+'" "'+str(cpp)+'" /Fo"'+str(obj)+'" /Fe"'+str(exe)+'" /link /LIBPATH:"'+str(qt/'lib')+'" Qt5Core.lib'
    cmd=ART/'compile.cmd';cmd.write_text('@echo off\n'+command+'\nexit /b %errorlevel%\n',newline='\r\n')
    with (LOG/'compile.stdout.log').open('xb')as stdout,(LOG/'compile.stderr.log').open('xb')as stderr:
        done=subprocess.run(['cmd.exe','/d','/c',str(cmd)],stdout=stdout,stderr=stderr,cwd=ART,timeout=300,creationflags=0x08000000)
    state['compiler_returncode']=done.returncode;save();assert done.returncode==0
    observed_compiler=Path((LOG/'compiler-path.txt').read_text(encoding='utf-8-sig').splitlines()[0]);assert observed_compiler==compiler
    env=dict(os.environ,PATH=str(qt/'bin')+';'+os.environ.get('PATH',''))
    done=subprocess.run([str(exe),r'E:\Nmsdk-AxoneTimeLearner-Data',str(CTL/'retained-main235-catalog-join-01/result.json')],capture_output=True,env=env,cwd=ART,timeout=300,creationflags=0x08000000)
    (LOG/'probe.stdout.log').write_bytes(done.stdout);(LOG/'probe.stderr.log').write_bytes(done.stderr);state['probe_returncode']=done.returncode;save();assert done.returncode==0
    value=json.loads(done.stdout);assert value['kind']=='axone_retained_p7_parent_metadata_probe'and value['checks_passed']==26 and len(value['checks'])==26 and len(set(value['checks']))==26
    assert value['actual_retained_parents']==10 and value['models_created']==0 and value['P7_native_binding_admitted']is False and value['global_catalog_fixture_is_source_only']is True
    assert Path(value['loaded_qt_core'])==qt/'bin/Qt5Core.dll'and record(cache)==cache_record
    state.update(complete=True,checks_passed=26,actual_retained_parents=10,probe=value,compiler_profile=cache_record,
        dependencies=[record(p)for p in (compiler,vcvars,qt/'lib/Qt5Core.lib',qt/'bin/Qt5Core.dll')],executable=record(exe))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
