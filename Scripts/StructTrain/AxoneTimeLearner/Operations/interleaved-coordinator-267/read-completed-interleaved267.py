"""Verify six completed compiler results and captured auxiliary identities; no recompile."""
import hashlib,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\1d437b4b')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False

def worker():
    out=Path.cwd();state=dict(kind='axone_interleaved267_finite_source_acceptance',finished=False,complete=False,models_executed=False,
        compiler_repeated=False,new_physical_tests_executed=0,full_SDK_compiled=False,full_runtime_accepted=False,
        original_owner_promoted=False,unknown_auxiliary_identities_not_inferred=True)
    save(out/'verification.json',state)
    try:
        owner=CTL/'interleaved267-source-qualification-02/qualification.json';o=read(owner)
        declaration=owner.parent/'source-files.json';declared=read(declaration);source=owner.parent/'source'
        syntax=DATA/'Reviews/interleaved267-syntax-02/syntax.json';s=read(syntax)
        inputs=[owner,owner.parent/'result.json',declaration,syntax,syntax.parent/'result.json',DATA/'Reviews/interleaved267-source-envelope-02/result.json'];originals={str(p):record(p)for p in inputs}
        original_owner=read(owner.parent/'result.json')
        assert original_owner['finished']and original_owner['complete']is False and original_owner['owned_job']['all_processes_closed']
        assert o['finished']is True and o['complete']is False and o['source_files_verified']==len(declared)==610
        assert o['root_commit']=='8120e6c2b3ba98d6814e139af1a78d92f2a5fe80'and o['pulse_commit']=='c147663212eb460dd449a3937b64ebdc63659778'
        assert o['bin_commit']=='08e78d37be8230d8591d5ce2ecf2f41a06032892'and o['new_physical_tests_executed']==0
        manifest=read(CTL/'interleaved267-source-02/source.json')
        assert all(manifest[k]==o[k]for k in('root_commit','pulse_commit','bin_commit'))
        for r in manifest['files']:
            path=CTL/'interleaved267-source-02'/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
            assert path.read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',o['root_commit']+':'+r['workspace_path'])
        job=o['syntax_owned_job'];assert job==read(syntax.parent/'result.json')
        assert job['execution']=='descendants_remaining'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is True
        owned=read(syntax.parent/'owned-process.json');request=read(syntax.parent/'request.json')
        assert owned['job_name']==job['job_name']==request['job_name']and owned['creation_filetime']==job['process_times']['creation_filetime']
        assert Path(request['entry']['path'])==CTL/'interleaved267-source-02/compile-interleaved267-syntax02.py'
        remaining=job['job_pids_after_main_signal'];assert len(remaining)==len(set(remaining))and remaining and set(remaining)==set(job['descendants_at_main_exit'])
        observer_path=CTL/'interleaved267-auxiliary-observer-02/result.json';observer=read(observer_path)
        assert observer['complete']and observer['finished']and observer['processes_stopped']is False and observer['job_limits_changed']is False
        assert observer['owned_job_result']==job and observer['observed_job']==owned
        observer_owner=read(CTL/'interleaved267-auxiliary-owner-02/result.json')
        assert observer_owner['finished']and observer_owner['complete']and natural(observer_owner['owned_job'])and observer_owner['observer']==observer
        observed={row['pid']:row for row in observer['auxiliaries']}
        for pid in remaining:
            row=observed[pid];assert row['job_membership_verified']and row['query_handle_retained']
            assert Path(row['executable']).name.lower()in('conhost.exe','vctip.exe','mspdbsrv.exe')
            assert row['same_handle_exit_times']['creation_filetime']==row['creation_filetime']and int(row['same_handle_exit_times']['exit_filetime'])>=int(job['process_times']['exit_filetime'])
            assert dict(path=row['executable'],**record(row['executable']))==row['image_record']
        inputs.append(observer_path);originals[str(observer_path)]=record(observer_path)
        assert s['finished']is True and s['complete']is True and s['syntax_files_checked']==len(s['commands'])==6
        assert all(s[k]is False for k in('models_executed','native_tests_executed','full_sdk_compiled','object_files_emitted'))
        names=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneManagedTraining.cpp',
            'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTraining.cpp','Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp','Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp']
        assert [r['workspace_path']for r in s['commands']]==names and all(r['returncode']==0 for r in s['commands'])
        for r in s['commands']:
            path=source/r['workspace_path'];assert dict(path=str(path),**record(path))==r['source']
            assert '/Zs'in r['arguments']and str(path)in r['arguments']
        compiler=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
        assert dict(path=str(compiler),**record(compiler))==s['compiler']
        assert s['compiler_image_before']==s['compiler']
        assert dict(path=s['context_cache']['path'],**record(s['context_cache']['path']))==s['context_cache']
        expected={};by_path={r['path']:r for r in declared};assert len(by_path)==610
        for repository,commit,scope,prefix in[(CACHE,o['root_commit'],'Tests/Integration',''),(CACHE/'Libraries/Nmsdk-PulseLib',o['pulse_commit'],'Core','Libraries/Nmsdk-PulseLib/')]:
            for row in git(repository,'ls-tree','-r','-z',commit,'--',scope).split(b'\0'):
                if not row:continue
                meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode().split();name=prefix+name.decode()
                assert mode in('100644','100755')and kind=='blob'and name not in expected
                expected[name]=oid
        assert {k:r['blob']for k,r in by_path.items()}==expected
        assert {p.relative_to(source).as_posix()for p in source.rglob('*')if p.is_file()}==set(expected)
        for name,oid in expected.items():
            raw=(source/name).read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
            assert record(source/name)=={k:by_path[name][k]for k in('bytes','sha256')}
        protocol=json.loads(git(CACHE/'Bin','show',o['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-training-source-v1.json'))
        for r in protocol['source_records']:
            raw=(source/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            assert len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256']
        tests=re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)',(source/'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc').read_text())
        assert len(tests)==len(set(tests))==20 and ['AxoneArborInterleavedTrainingCheck.'+name for name in tests]==protocol['physical_tests_declared']
        before=source_closure(BASE);active_before=source_closure(ACTIVE)
        assert before['root']['head']=='ce7def2ee29790f77d791f5d43e3da7780ab3fb6'
        assert active_before['root']['head']=='1d437b4b11aa0d069bc42c2a471318b0a0160761'
        assert all(v['status']==''and ('recorded_gitlink'not in v or v['recorded_gitlink']==v['head'])for closure in(before,active_before)for v in closure.values())
        assert not any(p.suffix.lower()in('.obj','.exe','.pdb')for p in syntax.parent.rglob('*')if p.is_file())
        assert all(record(source/name)=={k:by_path[name][k]for k in('bytes','sha256')}for name in expected)
        assert source_closure(BASE)==before and source_closure(ACTIVE)==active_before and {str(p):record(p)for p in inputs}==originals
        state.update(complete=True,root_commit=o['root_commit'],pulse_commit=o['pulse_commit'],source_files_verified=610,
            actual_translation_units_syntax_checked=6,source_projection_unchanged=True,compiled_SDKs_unchanged=True,
            original_failure_preserved=True,original_syntax_job=job,evidence=[dict(path=k,**v)for k,v in originals.items()],
            scope='Six completed MSVC syntax results and exact sources only; negative original Job is preserved; no Native attested')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'verification.json',state);return 0 if state['complete']else 1

def main():
    config=read(CTL/'interleaved267-finite-source-01/source.json');own=Path(__file__);assert record(own)==config['entry_record']
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    pack=CTL/config['pack']['name'];assert record(pack)=={k:config['pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    assert own.read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',config['producer_source_commit']+':'+config['workspace_path'])
    out=CTL/'interleaved267-finite-01';assert not out.exists();out.mkdir()
    state=dict(kind='axone_interleaved267_finite_owner',finished=False,complete=False,models_executed=False,
        compiler_repeated=False,full_runtime_accepted=False,producer_source_commit=config['producer_source_commit']);save(out/'result.json',state)
    try:
        review=DATA/'Reviews/interleaved267-finite-01'
        with OwnedWorker(python=sys.executable,entry=own,arguments=['--worker'],output=review,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1200)as w:job=w.wait()
        state['owned_job']=job;save(out/'result.json',state);assert natural(job)
        r=read(review/'verification.json');assert r['finished']is True and r['complete']is True
        state.update(complete=True,source_files_verified=r['source_files_verified'],actual_translation_units_syntax_checked=6,
            original_failure_preserved=True,readback_record=dict(path=str(review/'verification.json'),**record(review/'verification.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
