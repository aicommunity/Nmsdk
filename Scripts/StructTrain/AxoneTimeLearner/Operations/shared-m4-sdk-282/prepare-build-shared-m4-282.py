"""Bounded preparation and first full build of the shared-training SDK."""
import ast,ctypes,hashlib,json,os,re,shutil,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436')
OWN=C/'shared-m4-sdk282-source-01';OUT=C/'shared-m4-sdk282-build-owner-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
BRANCH='work/axone_timelearner/282-shared-m4-full-sdk'
PROTOCOL='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-m4-full-sdk-v1.json'
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def references():return {n:source_closure(Path(r'C:\Projects\nmsdk-axone-sdks')/n)for n in('3fad7436','732244a2','ce7def2e','b80d969b')}
def accepted_sources(config,sdk=None):
    source=C/'shared-m4-280-source-qualification-03/source'
    declared=[r for r in read(source.parent/'source-files.json')if r['workspace_path'].startswith(('Tests/Integration/','Libraries/Nmsdk-PulseLib/Core/'))]
    expected={r['workspace_path']:r for r in declared};assert len(expected)==len(declared)==614
    protocol=json.loads(git(CACHE/'Bin','show',config['bin']+':'+PROTOCOL))
    receipt=Path(protocol['source_acceptance']['path']);assert record(receipt)=={k:protocol['source_acceptance'][k]for k in('bytes','sha256')}
    proof=read(receipt);owner=read(C/'shared-m4-280-completed-admission-02/result.json')
    assert owner['finished']and owner['complete']and natural(owner['owned_job'])and owner['verification']==proof
    assert proof['complete']and proof['finished']and proof['CPP_namespace_files']==614 and proof['actual_translation_units_syntax_checked']==1
    assert proof['source_tests_passed']==14 and proof['new_physical_cases_declared']==80 and proof['generated_and_published_configs']==81
    assert read(source.parent/'result.json')['root_commit']==protocol['accepted_source_root']
    assert protocol['accepted_pulse']=='67de11685dbbdbf6da35a5507b976c165af7474a'
    heads={r['path']:r['head']for r in config['repositories']};assert config['root']==heads['']and config['bin']==heads['Bin']
    assert heads['Libraries/Nmsdk-PulseLib']==protocol['accepted_pulse']
    actual={}
    for path,scope,prefix in(('', 'Tests/Integration',''),('Libraries/Nmsdk-PulseLib','Core','Libraries/Nmsdk-PulseLib/')):
        for entry in git(CACHE/path,'ls-tree','-r','-z',heads[path],'--',scope).split(b'\0'):
            if not entry:continue
            meta,name=entry.split(b'\t',1);mode,kind,oid=meta.decode().split();name=prefix+name.decode()
            assert mode in('100644','100755')and kind=='blob'and name not in actual;actual[name]=oid
    assert actual=={name:r['blob']for name,r in expected.items()},'CPP_changed_after_accepted_source'
    for name,row in expected.items():
        assert record(source/name)=={k:row[k]for k in('bytes','sha256')}
        if sdk is not None:
            raw=(source/name).read_bytes();physical=(sdk/name).read_bytes()
            assert physical==raw or (b'\0'not in physical[:8000]and physical.replace(b'\r\n',b'\n')==raw),'checkout_not_published_source:'+name
    ids=protocol['expected_test_ids']
    prior=json.loads(git(CACHE/'Bin','show',config['bin']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-training-full-sdk-v1.json'))['expected_test_ids']
    index_name=protocol['shared_m4_index']['workspace_path'];assert index_name.startswith('Bin/')
    index_raw=git(CACHE/'Bin','show',config['bin']+':'+index_name[4:]).replace(b'\r\n',b'\n')
    assert len(index_raw)==protocol['shared_m4_index']['canonical_lf_bytes']and hashlib.sha256(index_raw).hexdigest()==protocol['shared_m4_index']['canonical_lf_sha256']
    index=json.loads(index_raw);added=index['expected_test_ids']
    assert len(prior)==216 and len(added)==len(index['conditions'])==80 and ids==prior+added and len(set(ids))==296
    for row in index['conditions']:
        raw=git(CACHE/'Bin','show',config['bin']+':'+row['workspace_path'][4:]).replace(b'\r\n',b'\n')
        assert len(raw)==row['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==row['canonical_lf_sha256']
    assert protocol['old_native216_repeated']is False and protocol['physical_tests_executed_by_build']==0
    assert protocol['compiler_jobs']==2 and protocol['build_job_memory_bytes']==8*1024**3 and protocol['build_job_maximum_processes']==64
    assert protocol['runtime_execution_allowed']is False and protocol['models_executed']is False
    return protocol
def preflight_worker():
    state=dict(kind='axone_shared_m4_sdk282_preflight',finished=False,complete=False,models_executed=False,compilers_executed=False)
    try:
        config=read(OWN/'source.json');before=references();assert config['branch']==BRANCH
        for package in config['packs']:
            path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
            with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0,done.stderr.decode(errors='replace')
        trees={r['path']:r['head']for r in config['repositories']}
        for path in('Bin','Libraries/Nmsdk-PulseLib','Rdk'):assert git(CACHE,'rev-parse',config['root']+':'+path).decode().strip()==trees[path]
        parsed={};calls=0
        for row in config['files']:
            p=OWN/row['name'];assert record(p)=={k:row[k]for k in('bytes','sha256')}
            raw=git(CACHE,'show',config['producer_root']+':'+row['workspace_path']);assert p.read_bytes()==raw
            if p.suffix=='.py':
                tree=ast.parse(raw,filename=row['workspace_path']);parsed[row['name']]=tree
                for node in ast.walk(tree):
                    if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id=='OwnedWorker':
                        keywords={k.arg:k.value for k in node.keywords};assert 1<=ast.literal_eval(keywords['maximum_processes'])<=64;calls+=1
            else:
                assert p.suffix=='.ps1'
                code="$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseFile('"+str(p)+"',[ref]$t,[ref]$e);if($e.Count){exit 1}"
                assert subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000).returncode==0
        assert calls==5
        protocol=accepted_sources(config)
        settings=next(n for n in ast.walk(parsed['Run-Server15SharedM4Build282.py'])if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='dict'and any(k.arg=='PreflightTargets'for k in n.keywords))
        values={k.arg:k.value for k in settings.keywords}
        assert ast.literal_eval(values['PreflightTargets'])==protocol['preflight_targets']and len(protocol['preflight_targets'])==4
        assert ast.literal_eval(values['Targets'])==protocol['full_targets']and ast.literal_eval(values['Jobs'])==2
        assert len(config['missing_checkout_files'])==48
        for row in config['missing_checkout_files']:assert git(CACHE/row['repository'],'show',trees[row['repository']]+':'+row['path'])
        assert references()==before
        state.update(complete=True,root_commit=config['root'],source_scripts_parsed=len(parsed),owned_worker_call_sites_checked=calls,
            physical_tests_declared=296,accepted_source_files=614,actual_preflight_targets=protocol['preflight_targets'],reference_sources=before)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def prepare_worker():
    state=dict(kind='axone_shared_m4_sdk282_exact_preparation',finished=False,complete=False,models_executed=False,compilers_executed=False)
    try:
        config=read(OWN/'source.json');root=config['root'];sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
        assert not sdk.exists(),'fresh_SDK_required';before=references();accepted_sources(config)
        with(OUT/'git.stdout.log').open('xb')as stdout,(OUT/'git.stderr.log').open('xb')as stderr:
            for row in config['repositories']:
                cache=CACHE/row['path'];bare=C/'arbor-source-refresh-transport-01'/(row['repo']+'.git')
                for package in config['packs']:
                    if package['repository_path']!=row['path']:continue
                    path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
                    with path.open('rb')as f:subprocess.run([str(GIT),'-c','gc.auto=0','--git-dir',str(bare),'index-pack','--stdin'],stdin=f,stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
                ref='refs/heads/'+BRANCH
                subprocess.run([str(GIT),'--git-dir',str(bare),'update-ref',ref,row['head'],'0'*40],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
                subprocess.run([str(GIT),'-c','gc.auto=0','-C',str(cache),'fetch','--no-recurse-submodules',str(bare),ref+':refs/remotes/origin/'+BRANCH],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
        assert shutil.disk_usage('C:/').free>=40*1024**3 and shutil.disk_usage(DATA).free>=64*1024**3
        initializer=C/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
        assert record(initializer)['sha256']=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
        args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),'-RootCommit',root,'-RootBranch',BRANCH,
            '-ModuleWorkBranch',BRANCH,'-CloneRoot',str(sdk),'-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
            '-EvidenceRoot',str(DATA/('Setup/prepare-axone-shared-'+root[:8]+'-01')),'-ExpectedVolumeSerial','CC129017']
        entry=OUT/'prepare.py';entry.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n');ast.parse(entry.read_bytes())
        with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=DATA/('Reviews/prepare-axone-shared-'+root[:8]+'-01'),
            memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1800)as worker_job:job=worker_job.wait()
        state['initializer_owned_job']=job;save(Path.cwd()/'verification.json',state);assert natural(job)
        initialized=read(DATA/('Setup/prepare-axone-shared-'+root[:8]+'-01/initialization.json'));assert initialized['completed']and initialized['root_commit']==root
        closure=source_closure(sdk);assert closure['root']['head']==root;accepted_sources(config,sdk)
        heads={r['path']:r['head']for r in config['repositories']}
        for row in config['missing_checkout_files']:
            assert(sdk/row['repository']/row['path']).read_bytes().replace(b'\r\n',b'\n')==git(CACHE/row['repository'],'show',heads[row['repository']]+':'+row['path']).replace(b'\r\n',b'\n')
        assert references()==before
        state.update(complete=True,root_commit=root,sdk=str(sdk),reference_sources=before,prepared_source_closure=closure,accepted_source_files=614,physical_tests_executed=0)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def memory():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    value=Memory();value.length=ctypes.sizeof(value);assert ctypes.WinDLL('kernel32',use_last_error=True).GlobalMemoryStatusEx(ctypes.byref(value));return int(value.available_physical)
def main():
    if sys.argv[1:]==['--preflight-worker']:return preflight_worker()
    if sys.argv[1:]==['--prepare-worker']:return prepare_worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();config=read(OWN/'source.json');root=config['root']
    state=dict(kind='axone_shared_m4_sdk282_full_build_owner',finished=False,complete=False,models_executed=False,compiler_jobs=2,root_commit=root,phase='source_preflight')
    def update():save(OUT/'result.json',state)
    update()
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--preflight-worker'],output=DATA/'Reviews/shared-m4-sdk282-preflight-01',
            memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker_job:job=worker_job.wait()
        state['preflight_owned_job']=job;update();preflight=read(DATA/'Reviews/shared-m4-sdk282-preflight-01/verification.json');state['preflight']=preflight;update();assert natural(job)and preflight['complete']
        state['phase']='preparing_new_exact_SDK';update()
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--prepare-worker'],output=DATA/'Reviews/shared-m4-sdk282-preparation-01',
            memory_bytes=3*1024**3,maximum_processes=64,maximum_wall_seconds=3600)as worker_job:job=worker_job.wait()
        state['preparation_owned_job']=job;update();prepared=read(DATA/'Reviews/shared-m4-sdk282-preparation-01/verification.json');state['preparation']=prepared;update();assert natural(job)and prepared['complete']
        state['phase']='waiting_for_compiler_memory';update();deadline=time.monotonic()+2*86400
        while True:
            available=memory();state.update(last_available_physical_bytes=available,last_probe_unix=time.time());update()
            if available>=12*1024**3:break
            assert time.monotonic()<deadline,'compiler_memory_wait_deadline';time.sleep(10)
        sdk=Path(prepared['sdk']);review=DATA/('Reviews/build-axone-shared-'+root[:8]+'-01')
        assert not review.exists()and not(OUT/'build-controller').exists(),'first_compiler_attempt_required'
        state['phase']='first_full_two_compiler_build';update()
        with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15SharedM4Build282.py',
            arguments=['--root-commit',root,'--output',str(OUT/'build-controller')],output=review,
            memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=21600)as worker_job:job=worker_job.wait()
        state['build_owned_job']=job;update();assert job['all_processes_closed']
        built=read(OUT/'build-controller/result.json');state['build_result']=built;state['reference_sources_after']=references();update()
        assert state['reference_sources_after']==prepared['reference_sources']and natural(job)and built['complete']and built['full_sdk_compiled']
        state.update(complete=True,phase='real_native_execution_and_science_still_required',full_P8_accepted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
