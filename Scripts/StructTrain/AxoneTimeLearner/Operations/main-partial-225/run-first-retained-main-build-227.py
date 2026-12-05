"""Import exact publication packs and build a fresh retained-main SDK on .15."""
import ast,ctypes,hashlib,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((CTL/'retained-main-build227.json').read_bytes())
root=config['root'];branch='work/axone_timelearner/227-retained-window-continuation';sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
out=CTL/'retained-main-build227-owner-01';assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
state=dict(kind='axone_retained_main_first_build_owner',root_commit=root,finished=False,complete=False,models_executed=False,
    build_repeated=False,phase='source_transport')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    generated=read(CTL/'retained-main227-source-qualification-01/result.json')
    declared=read(CTL/'retained-main227-contract-qualification-02/result.json');syntax=read(CTL/'retained-main227-syntax-01/result.json')
    assert generated['complete']and generated['tests_passed']==9 and generated['new_presentations']==547
    assert declared['complete']and declared['tests_passed']==6 and declared['cpp_cases_declared']==51
    assert syntax['complete']and syntax['compiler_returncode']==0 and not syntax['models_executed']
    assert shutil.disk_usage('C:/').free>=32*1024**3 and shutil.disk_usage(DATA).free>=64*1024**3
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    m=Memory();m.length=ctypes.sizeof(m);assert ctypes.WinDLL('kernel32').GlobalMemoryStatusEx(ctypes.byref(m))and m.available_physical>=14*1024**3
    state['available_physical_before']=m.available_physical;save()
    with(out/'git.stdout.log').open('xb')as stdout,(out/'git.stderr.log').open('xb')as stderr:
        for row in config['repositories']:
            bare=CTL/'arbor-source-refresh-transport-01'/(row['repo']+'.git')
            if row.get('pack'):
                pack=CTL/row['pack'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
                for args in ([GIT,'-c','gc.auto=0','--git-dir',str(bare),'index-pack','--stdin'],
                    [GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/row['path']),'index-pack','--stdin']):
                    with pack.open('rb')as stream:subprocess.run(args,stdin=stream,stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
            ref='refs/heads/'+branch;probe=subprocess.run([GIT,'--git-dir',str(bare),'rev-parse','--verify',ref],stdout=subprocess.PIPE,stderr=stderr,creationflags=0x08000000)
            old=probe.stdout.decode().strip()if probe.returncode==0 else'0'*40;assert old==row['old']
            subprocess.run([GIT,'--git-dir',str(bare),'update-ref',ref,row['head'],old],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
            subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/row['path']),
                'fetch','--no-recurse-submodules','origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
    initializer=CTL/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'and not sdk.exists()
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),'-RootCommit',root,
        '-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),'-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
        '-EvidenceRoot',str(DATA/('Setup/prepare-retained-main-'+root[:8]+'-01')),'-ExpectedVolumeSerial','CC129017']
    entry=out/'prepare.py';text='import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n'
    ast.parse(text,filename=str(entry));entry.write_text(text)
    state['phase']='fresh_exact_sdk';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=DATA/('Reviews/prepare-retained-main-'+root[:8]+'-01'),
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['prepare_owned_job']=job;save();natural(job)
    state['phase']='first_full_three_compiler_build';save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15RetainedMainBuild.py',
        arguments=['--root-commit',root,'--output',str(out/'build-controller')],output=DATA/('Reviews/build-retained-main-continuation-'+root[:8]+'-01'),
        memory_bytes=12*1024**3,maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    built=read(out/'build-controller/result.json');assert built['complete']and built['full_sdk_compiled']and not built['models_executed']
    state.update(complete=True,phase='cpp51_and_physical_qualifications_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
