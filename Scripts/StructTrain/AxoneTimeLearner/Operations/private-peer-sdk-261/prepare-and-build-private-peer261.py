"""Build a fresh full SDK for the accepted private-peer code; run no models."""
import ast,ctypes,hashlib,importlib.util,json,os,re,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');REFERENCE=Path(r'C:\Projects\nmsdk-axone-sdks\0b08cc3c')
OWN=CTL/'private-peer-sdk261-source-01';out=CTL/'private-peer-sdk261-build-owner-01';assert not out.exists();out.mkdir()
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(REFERENCE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
state=dict(kind='axone_private_peer_full_SDK_build_owner',finished=False,complete=False,models_executed=False,
    old_scientific_jobs_restarted=False,compilation_of_242_repeated=False,compiler_jobs=1,phase='source_transport')
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')

def verified_private_sources(sdk,protocol):
    declaration=read(CTL/'private-peers259-source-qualification-02/source-files.json')
    expected={r['path']:r for r in declaration};assert len(expected)==607
    actual={}
    for repo,scope,prefix in((sdk,'Tests/Integration',''),(sdk/'Libraries/Nmsdk-PulseLib','Core','Libraries/Nmsdk-PulseLib/')):
        for row in subprocess.check_output([str(GIT),'-C',str(repo),'ls-tree','-r','-z','HEAD','--',scope],creationflags=0x08000000).split(b'\0'):
            if not row:continue
            meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode().split();assert kind=='blob'and mode in('100644','100755')
            actual[prefix+name.decode()]=oid
    assert actual=={k:r['blob']for k,r in expected.items()},'compiled_scopes_differ_from_accepted_five_unit_sources'
    for name,row in expected.items():
        accepted=(CTL/'private-peers259-source-qualification-02/source'/name).read_bytes()
        assert len(accepted)==row['bytes']and hashlib.sha256(accepted).hexdigest()==row['sha256']
        assert(sdk/name).read_bytes().replace(b'\r\n',b'\n')==accepted.replace(b'\r\n',b'\n')
    path=sdk/'Scripts/StructTrain/AxoneTimeLearner/generate_arbor_local_sequence_contract.py'
    spec=importlib.util.spec_from_file_location('private261_prior115',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    expected_ids=list(module.contracts(sdk)[module.FOUNDATIONS]['expected_test_ids']);assert len(expected_ids)==115
    for filename,suite,count,unit in[
        ('AxoneArborTrainingCohortChecks.inc','AxoneArborTrainingCohortCheck',15,'Test_PulseLib_AxoneNativeProbe.cpp'),
        ('AxoneArborFeedbackCohortChecks.inc','AxoneArborFeedbackCohortCheck',23,'Test_PulseLib_AxoneNativeProbe.cpp'),
        ('AxonePrivateMutationManagedChecks.inc','AxonePrivateMutationManagedCheck',8,'Test_PulseLib_AxoneManagedTraining.cpp'),
        ('AxonePrivateMutationLocalChecks.inc','AxonePrivateMutationLocalCheck',2,'Test_PulseLib_AxoneNativeProbe.cpp'),
        ('AxonePrivatePeerContinuationChecks.inc','AxonePrivatePeerContinuationCheck',12,'Test_PulseLib_AxoneNativeProbe.cpp')]:
        assert '#include "../Support/'+filename+'"'in(sdk/'Tests/Integration/Libraries'/unit).read_text()
        ids=[suite+'.'+v for v in re.findall(r'TEST_F\('+suite+r',\s*(\w+)\)',(sdk/'Tests/Integration/Support'/filename).read_text())]
        assert len(ids)==len(set(ids))==count;expected_ids.extend(ids)
    assert len(expected_ids)==len(set(expected_ids))==175 and expected_ids==protocol['expected_test_ids']
    state.update(accepted_private_CPP_sources_verified=607,actual_physical_test_ids_declared=175,physical_tests_executed=0);save()

save()
try:
    config=read(OWN/'source.json');root=config['root'];branch='work/axone_timelearner/261-private-peer-full-sdk'
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8];assert not sdk.exists()and config['branch']==branch
    source=read(CTL/'authority-handoff251-completed-readback-01/result.json')
    assert source['finished']is True and source['complete']is True and source['Python_tests_passed']==286 and source['schema2_CPP_checks']==94
    assert source['Python286_repeated']is False and source['actual_canonical_translation_unit_syntax_checked']is True
    assert source['compiled_SDKs_unchanged']is True and source['source_projections_unchanged']is True
    assert all(natural(r['owned_job'])for r in source['stages'])
    artifact=read(CTL/'p7-completed-artifact253-owner-01/result.json');assert artifact['finished']is True and artifact['complete']is True and natural(artifact['owned_job'])
    feedback=read(CTL/'feedback-cohort248-source-qualification-01/result.json');assert feedback['finished']is True and feedback['complete']is True
    private_path=CTL/'private-peers259-completed-readback-01/result.json';private=read(private_path)
    assert private['finished']is True and private['complete']is True and private['source_files_verified']==607 and private['actual_translation_units_syntax_checked']==5
    assert natural(private['owned_job'])and private['compiler_repeated']is False and private['original_failure_preserved']is True
    previous_build=read(CTL/'combined-sdk255-build-owner-01/result.json');assert previous_build['finished']and previous_build['build_owned_job']['all_processes_closed']
    artifact260=read(DATA/'Reviews/cohort-foundations260-artifact-admission-01/verification.json')
    assert artifact260['finished']is True and artifact260['complete']is True and artifact260['models_executed']is False
    state.update(current_P7_source_accepted=True,feedback248_source_accepted=True,completed244_artifacts_reused_without_build=True,
        prerequisite_evidence=[dict(path=str(p),**record(p))for p in(CTL/'authority-handoff251-completed-readback-01/result.json',CTL/'p7-completed-artifact253-owner-01/result.json',CTL/'feedback-cohort248-source-qualification-01/result.json',private_path)])
    save()
    missing=read(CTL/'p7-sdk243-build-owner-01/missing-checkout-files.json')
    assert len(missing)==48 and sorted(missing,key=lambda r:(r['repository'],r['path']))==sorted(config['missing_checkout_files'],key=lambda r:(r['repository'],r['path']))
    before=source_closure(REFERENCE);main_before=source_closure(Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b'))
    assert all(v['status']==''for v in before.values())and all(v['status']==''for v in main_before.values())
    with(out/'git.stdout.log').open('xb')as stdout,(out/'git.stderr.log').open('xb')as stderr:
        for r in config['repositories']:
            repo=CACHE/r['path'];bare=CTL/'arbor-source-refresh-transport-01'/(r['repo']+'.git')
            for pack_record in r.get('packs',[]):
                pack=CTL/pack_record['name'];assert record(pack)=={k:pack_record[k]for k in('bytes','sha256')}
                for args in([str(GIT),'-c','gc.auto=0','--git-dir',str(bare),'index-pack','--stdin'],
                    [str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin']):
                    with pack.open('rb')as f:subprocess.run(args,stdin=f,stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
            ref='refs/heads/'+branch
            subprocess.run([str(GIT),'--git-dir',str(bare),'update-ref',ref,r['head'],'0'*40],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
            subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
                str(bare),ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True,creationflags=0x08000000)
    for r in config['files']:
        path=OWN/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')};ast.parse(path.read_bytes(),filename=r['name'])
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',root+':'+r['workspace_path']],creationflags=0x08000000)
        assert path.read_bytes().replace(b'\r\n',b'\n')==raw
    protocol=json.loads(subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',config['bin']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-private-peer-full-sdk-v1.json'],creationflags=0x08000000))
    assert protocol['compiler_jobs']==1 and protocol['models_executed']is False and protocol['runtime_execution_allowed']is False and protocol['missing_checkout_files']==48
    assert protocol['kind']=='axone_private_peer_full_sdk_protocol'and protocol['P8_engineering_checks_still_required']==175
    assert protocol['accepted_CPP_source_root']=='20d0252eea6d16dc0b40a67ff8b4486aeff6b057'and protocol['accepted_CPP_pulse_commit']=='dac76e0d8e58ebc64d472ae2fe64af8a8ee04d8a'
    # Confirm every omitted historical blob is directly available in the cache,
    # before checkout; do not rely on a deeper alternate or a network lazy fetch.
    for r in missing:
        repo=CACHE/r['repository'];commit=next(item['head']for item in config['repositories']if item['path']==r['repository'])
        raw=subprocess.check_output([str(GIT),'-C',str(repo),'show',commit+':'+r['path']],creationflags=0x08000000)
        assert raw
    state.update(root_commit=root,bin_commit=config['bin'],phase='fresh_exact_SDK',original_243_and_244_failures_preserved=True,
        accepted286_and94_source_results_reused_without_replay=True,explicit_missing_source_blobs_checked=48);save()
    assert shutil.disk_usage('C:/').free>=40*1024**3 and shutil.disk_usage('E:/').free>=64*1024**3
    initializer=CTL/'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
    assert hashlib.sha256(initializer.read_bytes()).hexdigest()=='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
    args=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(initializer),
        '-RootCommit',root,'-RootBranch',branch,'-ModuleWorkBranch',branch,'-CloneRoot',str(sdk),
        '-ReferenceRoot',r'C:\Projects\nmsdk-axone-sdks\3b311fbe','-EvidenceRoot',str(DATA/('Setup/prepare-axone-admission-'+root[:8]+'-01')),'-ExpectedVolumeSerial','CC129017']
    entry=out/'prepare.py';entry.write_text('import subprocess\nargs='+repr(args)+'\np=subprocess.run(args,creationflags=0x08000000)\nraise SystemExit(p.returncode)\n')
    with OwnedWorker(python=sys.executable,entry=entry,arguments=[],output=DATA/('Reviews/prepare-axone-admission-'+root[:8]+'-01'),
        memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['prepare_owned_job']=job;save();assert natural(job)
    prepared=read(DATA/('Setup/prepare-axone-admission-'+root[:8]+'-01/initialization.json'));assert prepared['completed']and prepared['root_commit']==root
    verified_private_sources(sdk,protocol)
    for r in missing:
        repo=sdk/r['repository'];actual=(repo/r['path']).read_bytes()
        published=subprocess.check_output([str(GIT),'-C',str(repo),'show','HEAD:'+r['path']],creationflags=0x08000000)
        assert actual.replace(b'\r\n',b'\n')==published.replace(b'\r\n',b'\n')
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    m=Memory();m.length=ctypes.sizeof(m);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    assert kernel.GlobalMemoryStatusEx(ctypes.byref(m))and m.available_physical>=10*1024**3,'single_compiler_memory_preflight'
    state.update(phase='first_full_single_compiler_build',available_memory_before_build=int(m.available_physical));save()
    with OwnedWorker(python=sys.executable,entry=sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15AxoneAdmissionBuild255.py',
        arguments=['--root-commit',root,'--output',str(out/'build-controller')],output=DATA/('Reviews/build-axone-admission-'+root[:8]+'-01'),
        memory_bytes=6*1024**3,maximum_processes=64,maximum_wall_seconds=6*3600)as worker:job=worker.wait()
    state['build_owned_job']=job;save();built=read(out/'build-controller/result.json');state['full_build_result']=built;save()
    assert natural(job)and built['complete']and built['full_sdk_compiled']and built['actual_P7_translation_unit_compiled']and built['actual_P8_translation_unit_compiled']
    assert source_closure(REFERENCE)==before and source_closure(Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b'))==main_before
    state.update(complete=True,phase='runtime_and_one_plus_ten_still_required',reference_and_active_main_sources_unchanged=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
