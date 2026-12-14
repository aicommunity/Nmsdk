"""Bounded parse, Git-closure and exact195 declaration checks before SDK preparation."""
import ast,hashlib,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
OWN=C/'interleaved-sdk269-source-02';OUT=C/'interleaved-sdk269-preflight-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def worker():
    state=dict(kind='axone_interleaved195_SDK_preflight',finished=False,complete=False,models_executed=False,compilers_executed=False)
    target=Path.cwd()/'verification.json'
    try:
        config=read(OWN/'source.json');before=source_closure(BASE)
        package=config['tools_pack'];path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
        with path.open('rb')as stream:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
        assert not(C/'interleaved-sdk269-build-owner-02').exists(),'preparation_already_started'
        for repository in config['repositories']:
            for package in repository['packs']:
                path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
                with path.open('rb')as stream:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/repository['path']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
                assert done.returncode==0,done.stderr.decode(errors='replace')
        parsed={};bindings={}
        for row in config['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k]for k in('bytes','sha256')}
            published=git(CACHE,'show',config['producer_root']+':'+row['workspace_path']);assert path.read_bytes().replace(b'\r\n',b'\n')==published
            if path.suffix=='.py':parsed[row['name']]=ast.parse(published,filename=row['workspace_path'])
            else:
                assert path.suffix=='.ps1'
                code="$tokens=$null;$errors=$null;$null=[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$tokens,[ref]$errors);if($errors.Count){$errors|ForEach-Object {$_.Message};exit 1}"
                done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000);assert done.returncode==0,done.stdout.decode(errors='replace')
            bindings[row['workspace_path']]=record(path)
        calls=0
        for module in parsed.values():
            for node in ast.walk(module):
                if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id=='OwnedWorker':
                    values={keyword.arg:keyword.value for keyword in node.keywords}
                    assert 1<=ast.literal_eval(values['maximum_processes'])<=64,'declared_owned_worker_process_limit';calls+=1
        assert calls==5
        by_path={row['path']:row['head']for row in config['repositories']}
        for path in('Bin','Libraries/Nmsdk-PulseLib','Rdk'):assert git(CACHE,'rev-parse',config['root']+':'+path).decode().strip()==by_path[path]
        protocol=json.loads(git(CACHE/'Bin','show',config['bin']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-full-sdk-v1.json'))
        ids=protocol['expected_test_ids'];assert len(ids)==len(set(ids))==195
        prior=read(BASE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-private-peer-full-sdk-v1.json')['expected_test_ids']
        cpp=git(CACHE,'show',config['root']+':Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc').decode()
        new=['AxoneArborInterleavedTrainingCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)',cpp)]
        assert len(new)==len(set(new))==20 and ids==prior+new
        driver=parsed['Run-Server15InterleavedAdmissionBuild269.py']
        settings=next(node for node in ast.walk(driver)if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id=='dict'and any(k.arg=='PreflightTargets'for k in node.keywords))
        values={keyword.arg:keyword.value for keyword in settings.keywords}
        assert ast.literal_eval(values['PreflightTargets'])==protocol['preflight_targets']and len(protocol['preflight_targets'])==3
        assert ast.literal_eval(values['Targets'])==protocol['full_targets']and ast.literal_eval(values['Jobs'])==1
        assert protocol['build_job_memory_bytes']==6*1024**3 and protocol['build_job_maximum_wall_seconds']==21600
        assert protocol['runtime_execution_allowed']is False and protocol['models_executed']is False and protocol['pending_CPP_patch_compiler_admission']is True
        old={r['path']:r['blob']for r in read(C/'interleaved267-source-qualification-02/source-files.json')};current={}
        for repo,commit,scope,prefix in((CACHE,config['root'],'Tests/Integration',''),(CACHE/'Libraries/Nmsdk-PulseLib',by_path['Libraries/Nmsdk-PulseLib'],'Core','Libraries/Nmsdk-PulseLib/')):
            for row in git(repo,'ls-tree','-r','-z',commit,'--',scope).split(b'\0'):
                if not row:continue
                metadata,name=row.split(b'\t',1);mode,kind,oid=metadata.decode().split();assert kind=='blob'and mode in('100644','100755');current[prefix+name.decode()]=oid
        changed={name for name in current if current[name]!=old.get(name)}
        assert set(old)==set(current)and len(current)==610 and changed=={'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp'}
        for row in config['missing_checkout_files']:
            assert git(CACHE/row['repository'],'show',by_path[row['repository']]+':'+row['path'])
        assert source_closure(BASE)==before
        state.update(complete=True,root_commit=config['root'],metadata_producer_commit=config['producer_root'],source_scripts_parsed=len(parsed),PowerShell_registry_parsed=True,
            owned_worker_call_sites_checked=calls,launcher_process_cap=64,
            physical_tests_declared=195,prior_physical_tests_retained=175,new_physical_tests_declared=20,source_files=610,
            declared_CPP_changes=sorted(changed),pending_patch_requires_real_compilation=True,actual_preflight_targets=protocol['preflight_targets'],
            source_bindings=bindings,compiled_reference_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(target,state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_interleaved195_preflight_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=DATA/'Reviews/interleaved-sdk269-preflight-02',
            memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(DATA/'Reviews/interleaved-sdk269-preflight-02/verification.json');state['verification']=proof
        assert natural(job)and proof['complete']and proof['finished'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
