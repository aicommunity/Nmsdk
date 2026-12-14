"""Accept exact completed syntax evidence; never compile or calculate again."""
import hashlib,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\732244a2');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
OWN=C/'shared-training274-source-04';QUAL=C/'shared-training274-source-qualification-04'
OUT=C/'shared-training274-finite-01';REVIEW=DATA/'Reviews/shared-training274-finite-01'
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
def worker():
    state=dict(kind='axone_shared_training274_finite_source_acceptance',finished=False,complete=False,models_executed=False,
        compiler_repeated=False,new_physical_tests_executed=0,full_SDK_compiled=False,full_runtime_accepted=False,original_owner_promoted=False)
    try:
        manifest=read(OWN/'source.json');before=source_closure(BASE);active_before=source_closure(ACTIVE)
        for row in manifest['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k]for k in('bytes','sha256')}
            assert path.read_bytes()==git(CACHE,'show',manifest['root_commit']+':'+row['workspace_path'])
        assert Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes()
        inputs=[QUAL/'qualification.json',QUAL/'result.json',QUAL/'source-files.json']
        syntax=DATA/'Reviews/shared-training274-syntax-04';inputs +=[syntax/'syntax.json',syntax/'result.json',syntax/'owned-process.json',syntax/'request.json']
        observer_path=C/'shared-training274-auxiliary-observer-04/result.json';observer_owner=C/'shared-training274-auxiliary-owner-04/result.json'
        inputs +=[observer_path,observer_owner,DATA/'Reviews/shared-training274-source-envelope-04/result.json']
        originals={str(p):record(p)for p in inputs};o=read(QUAL/'qualification.json');owner=read(QUAL/'result.json')
        s=read(syntax/'syntax.json');job=read(syntax/'result.json');owned=read(syntax/'owned-process.json');request=read(syntax/'request.json')
        assert owner['finished']and owner['owned_job']['all_processes_closed']and o['finished']and o['source_files_verified']==613
        assert all(o[k]==manifest[k]for k in('root_commit','pulse_commit','bin_commit'))
        assert git(CACHE,'rev-parse',o['root_commit']+':Libraries/Nmsdk-PulseLib').decode().strip()==o['pulse_commit']
        assert o['syntax_owned_job']==job and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']
        assert owned['job_name']==job['job_name']==request['job_name']and owned['creation_filetime']==job['process_times']['creation_filetime']
        assert Path(request['entry']['path'])==OWN/'compile-shared-training274-04.py'
        observer=read(observer_path);oo=read(observer_owner)
        assert observer['finished']and observer['complete']and not observer['processes_stopped']and not observer['job_limits_changed']
        assert oo['finished']and oo['complete']and natural(oo['owned_job'])and oo['observer']==observer
        assert observer['owned_job_result']==job and observer['observed_job']==owned
        if not natural(job):
            assert job['execution']=='descendants_remaining'and job['descendants_terminated']and not owner['complete']and not o['complete']
            remaining=job['job_pids_after_main_signal'];assert remaining and len(remaining)==len(set(remaining))and set(remaining)==set(job['descendants_at_main_exit'])
            observed={r['pid']:r for r in observer['auxiliaries']}
            for pid in remaining:
                row=observed[pid];assert row['job_membership_verified']and row['query_handle_retained']
                assert Path(row['executable']).name.lower()in('conhost.exe','vctip.exe','mspdbsrv.exe')
                assert row['same_handle_exit_times']['creation_filetime']==row['creation_filetime']
                assert int(row['same_handle_exit_times']['exit_filetime'])>=int(job['process_times']['exit_filetime'])
                assert dict(path=row['executable'],**record(row['executable']))==row['image_record']
        assert s['finished']and s['complete']and s['syntax_files_checked']==len(s['commands'])==2
        names=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborSharedTraining.cpp','Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp']
        assert [r['workspace_path']for r in s['commands']]==names and all(r['returncode']==0 for r in s['commands'])
        assert all(not s[k]for k in('models_executed','native_tests_executed','full_sdk_compiled','object_files_emitted'))
        source=QUAL/'source';declared=read(QUAL/'source-files.json');by_path={r['path']:r for r in declared};assert len(by_path)==len(declared)==613
        expected={}
        for repo,commit,scope,prefix in((CACHE,o['root_commit'],'Tests/Integration',''),(CACHE/'Libraries/Nmsdk-PulseLib',o['pulse_commit'],'Core','Libraries/Nmsdk-PulseLib/')):
            for entry in git(repo,'ls-tree','-r','-z',commit,'--',scope).split(b'\0'):
                if not entry:continue
                meta,name=entry.split(b'\t',1);mode,kind,oid=meta.decode().split();name=prefix+name.decode()
                assert mode in('100644','100755')and kind=='blob'and name not in expected;expected[name]=oid
        assert expected=={p:r['blob']for p,r in by_path.items()}
        assert {p.relative_to(source).as_posix()for p in source.rglob('*')if p.is_file()}==set(expected)
        for name,oid in expected.items():
            raw=(source/name).read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
            assert record(source/name)=={k:by_path[name][k]for k in('bytes','sha256')}
        for r in s['commands']:
            path=source/r['workspace_path'];assert dict(path=str(path),**record(path))==r['source']and '/Zs'in r['arguments']and str(path)in r['arguments']
        assert s['compiler']==s['compiler_image_before']and record(s['compiler']['path'])=={k:s['compiler'][k]for k in('bytes','sha256')}
        assert record(s['context_cache']['path'])=={k:s['context_cache'][k]for k in('bytes','sha256')}
        protocol=json.loads(git(CACHE/'Bin','show',o['bin_commit']+':'+manifest['protocol_path']))
        for r in protocol['source_records']:
            raw=(source/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            assert len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256']
        ids=['AxoneArborSharedTrainingCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborSharedTrainingCheck,\s*(\w+)\)',(source/'Tests/Integration/Support/AxoneArborSharedTrainingChecks.inc').read_text())]
        assert len(ids)==len(set(ids))==21 and ids==protocol['physical_tests_declared']
        assert not any(p.suffix.lower()in('.obj','.exe','.pdb')for p in syntax.rglob('*')if p.is_file())
        assert source_closure(BASE)==before and source_closure(ACTIVE)==active_before and {str(p):record(p)for p in inputs}==originals
        state.update(complete=True,root_commit=o['root_commit'],pulse_commit=o['pulse_commit'],bin_commit=o['bin_commit'],source_files_verified=613,
            actual_translation_units_syntax_checked=2,new_physical_tests_declared=21,source_projection_unchanged=True,compiled_SDKs_unchanged=True,
            original_failure_preserved=True,evidence=[dict(path=k,**v)for k,v in originals.items()])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_shared_training274_finite_owner',finished=False,complete=False,models_executed=False,compiler_repeated=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1200)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);assert natural(job)
        proof=read(REVIEW/'verification.json');assert proof['finished']and proof['complete'];state.update(complete=True,qualification=proof)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
