import hashlib,io,json,os,shutil,subprocess,sys,traceback
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((ctl/'bound209.json').read_bytes())
root=config['root'];short=root[:8];branch='work/axone_timelearner/209-main-p6-first-execution'
out=ctl/'bound-main-p6-209-run-03';assert not out.exists();out.mkdir()
state=dict(kind='axone_bound_main_p6_first_execution_owner',schema_version=1,root_commit=root,finished=False,
           complete=False,phase='source_transport',training_repeated=False,native_replay_authorized=False)
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','');save()
try:
    with(out/'git.stdout.log').open('wb')as stdout,(out/'git.stderr.log').open('wb')as stderr:
        for row in config['packs']:
            pack=ctl/row['name'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git');ref='refs/heads/'+branch
            with pack.open('rb')as stream:subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            current=subprocess.check_output([git,'--git-dir',str(bare),'rev-parse',ref]).decode().strip()
            assert current in (row['old'],row['head'])
            if current!=row['head']:subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],row['old']],stdout=stdout,stderr=stderr,check=True)
            repo=cache/('Bin'if row['repo']=='bin'else'')
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
                'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
        for repo,relative,head in (('pulse','Libraries/Nmsdk-PulseLib','e97098bbb2110162163e4407aaa6f45a433c2467'),
            ('rdk','Rdk','daaf283632517911c08d8544b871b82e5a751945')):
            bare=ctl/'arbor-source-refresh-transport-01'/(repo+'.git');ref='refs/heads/'+branch
            objects=Path(subprocess.check_output([git,'-C',str(cache/relative),'rev-parse','--absolute-git-dir']).decode().strip())/'objects'
            cache_alternates=objects/'info/alternates'
            assert not cache_alternates.exists()or not cache_alternates.read_text().strip()
            alternate=bare/'objects/info/alternates';old=alternate.read_text()if alternate.exists()else''
            line=objects.as_posix()
            assert not old.strip()or old.strip()==line
            alternate.write_bytes((line+'\n').encode('utf-8'))
            state.setdefault('private_module_shared_object_sources',{})[repo]=str(objects);save()
            subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,head,'0'*40],stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/relative),
                'fetch','--no-recurse-submodules','origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    initializer=ctl/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/short;assert not sdk.exists()
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
        '-EvidenceRoot',str(data/'Setup'/('prepare-bound-main-p6-'+short+'-01')),'-ExpectedVolumeSerial','CC129017']
    entry=out/'prepare.py';entry.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0e7b1271')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    state['phase']='clean_bound_sdk_preparation';save()
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=data/'Reviews'/('prepare-bound-main-p6-'+short+'-01'),
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1200)as worker:job=worker.wait()
    state['prepare_owned_job']=job;save();natural(job)
    state['phase']='actual_first_start_preflight_and_full_build';save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15BoundMainP6Build.py',
        arguments=['--root-commit',root,'--output',str(out/'build-controller')],
        output=data/'Reviews'/('bound-main-p6-build-'+short+'-01'),memory_bytes=16*1024**3,
        maximum_processes=64,maximum_wall_seconds=7200)as worker:job=worker.wait()
    state['build_owned_job']=job;save();natural(job)
    build=read(out/'build-controller/result.json');assert build['finished']and build['complete']
    original=data/'Runtime'/(short+'-main-p6-release-01');runtime=data/'Runtime'/(short+'-main-p6-projection-01')
    assert not runtime.exists();full=inventory(original)
    excluded={k:v for k,v in full.items()if k.startswith('Lib.CMake/')and k.lower().endswith('.lib')}
    selected={k:v for k,v in full.items()if k not in excluded};assert excluded
    runtime.mkdir()
    for name in selected:
        target=runtime/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original/name,target)
    assert inventory(runtime)==selected and inventory(original)==full
    (out/'runtime-projection.json').write_text(json.dumps(dict(original_directory=str(original),projection_directory=str(runtime),
        copied_files=selected,excluded_static_link_archives=excluded,all_remaining_files_byte_equal=True),indent=2)+'\n')
    # Import the new SDK only in a separate process, preserving this owner's
    # already imported supervision implementation from the accepted old SDK.
    follow=out/'admission-and-matrix.py'
    code='''import io,json,os,sys,traceback
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
root=sys.argv[1];sdk=Path(sys.argv[2]);runtime=Path(sys.argv[3]);out=Path(sys.argv[4]);out.mkdir()
sys.path[:0]=[str(sdk),str(sdk/'Scripts/StructTrain/AxoneTimeLearner')]
import bind_main_axone_evaluation as binder
import generate_main_axone_evaluation_source as generator
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
from Scripts.StructTrain.TimeLearner.runtime import source_closure
data=Path(r'E:\\Nmsdk-AxoneTimeLearner-Data');short=root[:8]
os.environ['PATH']=str(Path(binder.GIT).parent)+os.pathsep+os.environ.get('PATH','')
state=dict(kind='axone_bound_main_p6_admission_and_matrix',root_commit=root,finished=False,complete=False,phase='actual_cpp25')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\\n')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    before=source_closure(sdk)
    cache=Path(r'C:\\Projects\\nmsdk-axone-builds')/(short+'-main-p6-release-01')/'CMakeCache.txt'
    attempt=data/'NativeChecks'/('main-evaluation-admission-full-'+short+'-01');assert not attempt.exists()
    args=['--source-root',str(sdk),'--runtime',str(runtime),'--cache',str(cache),
        '--protocol',str(sdk/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-bound-admission-v1.json'),
        '--data-root',str(data),'--output',str(attempt),'--archive-id',binder.h.ARCHIVE,
        '--expected-root-commit',root,'--wall-seconds','1800','--memory-bytes',str(2*1024**3)]
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        arguments=args,output=data/'Reviews'/('bound-main-p6-admission-'+short+'-01'),memory_bytes=3*1024**3,
        maximum_processes=16,maximum_wall_seconds=2100)as w:job=w.wait()
    state['admission_owned_job']=job;save();natural(job)
    seal=binder.h.load('first_execution_209_archive',sdk/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
    with redirect_stdout(io.StringIO()):seal.seal(SimpleNamespace(data_root=data,archive_id=binder.h.ARCHIVE,
        attempt=attempt,role='native',seal_id=attempt.name,maximum_bytes=256*1024**2,maximum_files=1000))
    pointer=data/'Seals'/attempt.name/'pointer.archive.json'
    admitted,proof=binder.declaration_admission(sdk,sdk,root,data,pointer,seal,generator)
    state.update(admission_pointer=str(pointer),admission_manifest_sha256=admitted['manifest']['sha256'],
        admission_readback=proof,phase='first_main_p6_group_and_independent_readers');save()
    matrix_out=out/'matrix/controller';matrix_out.parent.mkdir()
    args=['--source-root',str(sdk),'--data-root',str(data),'--runtime',str(runtime),'--cache',str(cache),
        '--output',str(matrix_out),'--plan',str(sdk/'Bin'/matrix.PLAN),'--root-commit',root,
        '--producer-root',root,'--plan-bin-commit',before['Bin']['head'],'--last-group','0']
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15MainEvaluationMatrix.py',
        arguments=args,output=data/'Reviews'/('main-evaluation-matrix-'+short+'-01'),memory_bytes=28*1024**3,
        maximum_processes=64,maximum_wall_seconds=4*86400)as w:job=w.wait()
    state['matrix_owned_job']=job;save();natural(job)
    value=json.loads((matrix_out/'result.json').read_bytes())
    assert value['complete']and value['native_finished']==[0]and value['readers_finished']==[0]and not value['full_matrix_complete']
    assert source_closure(sdk)==before
    state.update(complete=True,full_matrix_complete=False,completed_main_p6_groups=1,remaining_main_p6_groups=25)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
'''
    import ast;ast.parse(code);follow.write_text(code)
    state['phase']='owned_new_admission_then_first_main_group';save()
    with OwnedWorker(python=sys.executable,entry=follow,arguments=[root,str(sdk),str(runtime),str(out/'steps')],
        output=data/'Reviews'/('bound-main-p6-first-group-'+short+'-01'),memory_bytes=32*1024**3,
        maximum_processes=64,maximum_wall_seconds=6*86400)as worker:job=worker.wait()
    state['sequence_owned_job']=job;save();natural(job);state['complete']=True
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
