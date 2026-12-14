"""Prepare one exact SDK and compile the complete195 fixture inventory; no models."""
import ast,ctypes,hashlib,importlib.util,json,os,re,shutil,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
OWN=C/'interleaved-sdk269-source-02';OUT=C/'interleaved-sdk269-build-owner-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
BRANCH='work/axone_timelearner/269-interleaved-full-sdk';CPP='Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp'
PROTOCOL='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-full-sdk-v1.json'
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def reference_sources():return {name:source_closure(Path(r'C:\Projects\nmsdk-axone-sdks')/name)for name in('ce7def2e','1d437b4b','b80d969b')}
def verify_scopes(sdk,protocol):
    accepted=read(DATA/'Reviews/interleaved267-finite-01/verification.json')
    finite=read(C/'interleaved267-finite-01/result.json')
    assert accepted['complete']and accepted['finished']and accepted['source_files_verified']==610 and accepted['actual_translation_units_syntax_checked']==6
    assert finite['complete']and finite['finished']and natural(finite['owned_job'])
    old=read(C/'interleaved267-source-qualification-02/source-files.json');expected={r['path']:r for r in old};assert len(expected)==610
    actual={}
    for repo,prefix,scope in((sdk,'','Tests/Integration'),(sdk/'Libraries/Nmsdk-PulseLib','Libraries/Nmsdk-PulseLib/','Core')):
        for row in git(repo,'ls-tree','-r','-z','HEAD','--',scope).split(b'\0'):
            if not row:continue
            metadata,name=row.split(b'\t',1);mode,kind,oid=metadata.decode().split();assert kind=='blob'and mode in('100644','100755')
            actual[prefix+name.decode()]=oid
    assert set(actual)==set(expected)and {name for name in actual if actual[name]!=expected[name]['blob']}=={CPP},'unexpected_CPP_scope_change'
    patch=read(sdk/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-passive-boundary-v1.json')
    assert patch['candidate_pulse']==git(sdk/'Libraries/Nmsdk-PulseLib','rev-parse','HEAD').decode().strip()
    for name,oid in actual.items():
        raw=(sdk/name).read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
        if name==CPP:
            declaration=patch['changed_CPP'];assert declaration['workspace_path']==name
            assert len(raw)==declaration['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==declaration['canonical_lf_sha256']
        else:assert record(C/'interleaved267-source-qualification-02/source'/name)=={k:expected[name][k]for k in('bytes','sha256')}
    prior=read(BASE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-private-peer-full-sdk-v1.json')
    ids=list(prior['expected_test_ids']);assert len(ids)==len(set(ids))==175
    file=sdk/'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc'
    new=['AxoneArborInterleavedTrainingCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)',file.read_text())]
    assert len(new)==len(set(new))==20 and '#include "../Support/AxoneArborInterleavedTrainingChecks.inc"'in(sdk/'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp').read_text()
    assert ids+new==protocol['expected_test_ids']and len(set(ids+new))==195
    return dict(accepted_prior_source_files=610,accepted_prior_CPP_units=6,current_CPP_source_files=610,
        unchanged_source_files=609,pending_CPP_patch=CPP,patch_record=patch['changed_CPP'],declared_physical_tests=195,
        pending_patch_requires_actual_preflight_and_full_compile=True)
def prepare_worker():
    state=dict(kind='axone_interleaved195_exact_SDK_preparation',complete=False,finished=False,models_executed=False,compilers_executed=False)
    target=Path.cwd()/'verification.json';save(target,state)
    try:
        config=read(OWN/'source.json');root=config['root'];sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
        assert config['branch']==BRANCH and not sdk.exists(),'fresh_SDK_required'
        before=reference_sources();assert all(v['status']==''for closure in before.values()for v in closure.values())
        with(OUT/'git.stdout.log').open('xb')as stdout,(OUT/'git.stderr.log').open('xb')as stderr:
            for row in config['repositories']:
                cache=CACHE/row['path'];bare=C/'arbor-source-refresh-transport-01'/(row['repo']+'.git')
                for package in row.get('packs',[]):
                    path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
                    for args in([str(GIT),'-c','gc.auto=0','--git-dir',str(bare),'index-pack','--stdin'],[str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache),'index-pack','--stdin']):
                        with path.open('rb')as stream:subprocess.run(args,stdin=stream,stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
                ref='refs/heads/'+BRANCH
                subprocess.run([str(GIT),'--git-dir',str(bare),'update-ref',ref,row['head'],'0'*40],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
                subprocess.run([str(GIT),'-c','gc.auto=0','-C',str(cache),'fetch','--no-recurse-submodules',str(bare),ref+':refs/remotes/origin/'+BRANCH],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
        for row in config['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k]for k in('bytes','sha256')}
            if path.suffix=='.py':ast.parse(path.read_bytes(),filename=row['workspace_path'])
            else:assert path.suffix=='.ps1' # Its exact bytes passed the PowerShell preflight parser.
            assert path.read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',config['producer_root']+':'+row['workspace_path'])
        protocol=json.loads(git(CACHE/'Bin','show',config['bin']+':'+PROTOCOL))
        assert protocol['kind']=='axone_interleaved_full_sdk_protocol'and protocol['runtime_execution_allowed']is False
        assert protocol['compiler_jobs']==1 and protocol['P8_engineering_checks_still_required']==195
        missing=read(C/'p7-sdk243-build-owner-01/missing-checkout-files.json')
        assert len(missing)==48 and sorted(missing,key=lambda r:(r['repository'],r['path']))==sorted(config['missing_checkout_files'],key=lambda r:(r['repository'],r['path']))
        for row in missing:
            commit=next(r['head']for r in config['repositories']if r['path']==row['repository'])
            assert git(CACHE/row['repository'],'show',commit+':'+row['path'])
        assert shutil.disk_usage('C:/').free>=40*1024**3 and shutil.disk_usage(DATA).free>=64*1024**3
        initializer=C/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
        assert record(initializer)['sha256']=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
        args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),'-RootCommit',root,'-RootBranch',BRANCH,
            '-ModuleWorkBranch',BRANCH,'-CloneRoot',str(sdk),'-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe',
            '-EvidenceRoot',str(DATA/('Setup/prepare-axone-admission-'+root[:8]+'-01')),'-ExpectedVolumeSerial','CC129017']
        entry=OUT/'prepare.py';entry.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
        ast.parse(entry.read_bytes(),filename=str(entry))
        with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=DATA/('Reviews/prepare-axone-admission-'+root[:8]+'-01'),
            memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1800)as worker:job=worker.wait()
        state['initializer_owned_job']=job;save(target,state);assert natural(job)
        initialized=read(DATA/('Setup/prepare-axone-admission-'+root[:8]+'-01/initialization.json'))
        assert initialized['completed']and initialized['root_commit']==root
        closure=source_closure(sdk)
        assert closure['root']['head']==root and all(row['status']==''and ('recorded_gitlink'not in row or row['head']==row['recorded_gitlink'])for row in closure.values())
        proof=verify_scopes(sdk,protocol)
        for row in missing:assert(sdk/row['repository']/row['path']).read_bytes().replace(b'\r\n',b'\n')==git(sdk/row['repository'],'show','HEAD:'+row['path']).replace(b'\r\n',b'\n')
        assert reference_sources()==before
        state.update(complete=True,root_commit=root,source_admission=proof,sdk=str(sdk),reference_sources_before=before,reference_sources_after=before,
            initializer_unchanged=record(initializer),prepared_source_closure=closure,full_SDK_compiled=False,physical_tests_executed=0)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(target,state);return 0 if state['complete']else 1
def available_memory():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    value=Memory();value.length=ctypes.sizeof(value);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    assert kernel.GlobalMemoryStatusEx(ctypes.byref(value));return int(value.available_physical)
def main():
    if sys.argv[1:]==['--prepare-worker']:return prepare_worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();config=read(OWN/'source.json');root=config['root']
    state=dict(kind='axone_interleaved195_full_SDK_build_owner',finished=False,complete=False,models_executed=False,compiler_jobs=1,
        root_commit=root,old_builds_or_models_repeated=False,phase='preparing_exact_new_SDK')
    def update():save(OUT/'result.json',state)
    update()
    try:
        preflight=read(C/'interleaved-sdk269-preflight-02/result.json')
        assert preflight['finished']and preflight['complete']and natural(preflight['owned_job'])and preflight['verification']['root_commit']==root
        assert preflight['verification']['metadata_producer_commit']==config['producer_root']
        refused=read(C/'interleaved-sdk269-build-owner-01/result.json')
        assert refused['finished']and refused['complete']is False and 'owned_worker_process_limit'in refused['error']and 'preparation_owned_job'not in refused
        state['original_prestart_refusal_preserved']=record(C/'interleaved-sdk269-build-owner-01/result.json');update()
        state['preflight']=record(C/'interleaved-sdk269-preflight-02/result.json');update()
        short=root[:8];sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/short
        review=DATA/('Reviews/build-axone-admission-'+short+'-01')
        assert not review.exists()and not(DATA/('Runtime/'+short+'-axone-admission-release-01')).exists(),'compiler_already_started_do_not_retry'
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--prepare-worker'],output=DATA/'Reviews/interleaved-sdk269-preparation-02',
            memory_bytes=3*1024**3,maximum_processes=64,maximum_wall_seconds=3600)as worker:job=worker.wait()
        state['preparation_owned_job']=job;update();prepared=read(DATA/'Reviews/interleaved-sdk269-preparation-02/verification.json');state['preparation']=prepared;update()
        assert natural(job)and prepared['complete']and prepared['finished']
        state.update(phase='waiting_for_single_compiler_memory',required_available_physical_bytes=10*1024**3);update()
        deadline=time.monotonic()+2*86400
        while True:
            memory=available_memory();state.update(last_available_physical_bytes=memory,last_probe_unix=time.time());update()
            if memory>=10*1024**3:break
            assert time.monotonic()<deadline,'single_compiler_memory_wait_deadline';time.sleep(10)
        assert not review.exists()and not(OUT/'build-controller').exists(),'compiler_already_started_do_not_retry'
        state['phase']='first_full_single_compiler_build';update()
        with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15InterleavedAdmissionBuild269.py',
            arguments=['--root-commit',root,'--output',str(OUT/'build-controller')],output=review,
            memory_bytes=6*1024**3,maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
        state['build_owned_job']=job;update();assert job['all_processes_closed']
        built=read(OUT/'build-controller/result.json');state['full_build_result']=built
        state['reference_sources_after_build']=reference_sources();state['reference_sources_unchanged']=state['reference_sources_after_build']==prepared['reference_sources_before'];update()
        assert state['reference_sources_unchanged']and natural(job)and built['complete']and built['full_sdk_compiled']and built['actual_interleaved_translation_unit_compiled']
        state.update(complete=True,phase='runtime195_and_one_plus_ten_admission_still_required',full_P8_accepted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
