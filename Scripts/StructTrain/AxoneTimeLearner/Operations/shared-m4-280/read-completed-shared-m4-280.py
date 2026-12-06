"""Admit completed source/compile evidence; never repeat tests, compiler or models."""
import ast,hashlib,importlib.util,json,os,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\ce7def2e')
OWN=C/'shared-m4-280-readback-source-02';SOURCE=C/'shared-m4-280-source-qualification-03/source';OUT=C/'shared-m4-280-completed-admission-02'
REVIEW=DATA/'Reviews/shared-m4-280-completed-readback-02';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def worker():
    state=dict(kind='axone_shared_m4_completed_source_admission',finished=False,complete=False,models_executed=False,compiler_or_tests_repeated=False,
        original_source03_owner_promoted=False,new_physical_tests_executed=0,full_SDK_compiled=False,full_P8_accepted=False)
    try:
        m=read(OWN/'source.json')
        for package in m['packs']:
            path=C/package['name'];assert record(path)=={k:package[k]for k in('bytes','sha256')}
            with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',m['root_commit']+':'+m['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes()and record(__file__)==m['entry_record'];ast.parse(raw)
        before={str(p):source_closure(p)for p in(SDK,ACTIVE)}
        qpath=SOURCE.parent/'result.json';q=read(qpath);owner=read(C/'shared-m4-280-source-owner-03/result.json')
        assert q['finished']and q['complete']is False and owner['finished']and owner['complete']is False and owner['owned_job']['all_processes_closed']and owner['qualification']==q
        assert q['root_commit']=='53d4be3c087bce6de1dbe69e25d82ead1c403da6'and q['cpp_namespace_files']==614 and q['production_Core_unchanged']and q['prior_native_declarations_unchanged']
        assert q['source14_repeated']is False and q['source14_inputs_unchanged']is True and natural(q['test_owned_job'])
        checks=read(DATA/'Reviews/shared-m4-280-source-checks-02/checks.json');assert checks['complete']and checks['tests_run']==14 and checks['failures']==checks['errors']==checks['skipped']==0
        assert all(record(r['path'])=={k:r[k]for k in('bytes','sha256')}for r in q['source14_evidence'])
        syntax_path=DATA/'Reviews/shared-m4-280-syntax-03/syntax.json';syntax=read(syntax_path);job=read(syntax_path.with_name('result.json'))
        assert syntax==q['syntax']and job==q['syntax_owned_job']and syntax['finished']and syntax['complete']and syntax['returncode']==0 and syntax['actual_translation_units_syntax_checked']==1
        assert not syntax['models_executed']and not syntax['native_tests_executed']and not syntax['object_files_emitted']and not syntax['full_SDK_compiled']
        assert job['execution']=='descendants_remaining'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and job['descendants_terminated']
        assert job['job_name']==r'Local\AxoneWorker-42f1540c-d182-480e-9452-6bf948ef2f9e'and job['process_times']['creation_filetime']=='134410599011202741'
        assert job['job_pids_after_main_signal']==job['descendants_at_main_exit']==[13908]
        assert '/Zs'in syntax['arguments']and record(syntax['compiler']['path'])=={k:syntax['compiler'][k]for k in('bytes','sha256')}
        assert record(syntax['context_cache']['path'])=={k:syntax['context_cache'][k]for k in('bytes','sha256')}
        assert record(syntax['published_CMake']['path'])=={k:syntax['published_CMake'][k]for k in('bytes','sha256')}
        assert record(syntax['source']['path'])=={k:syntax['source'][k]for k in('bytes','sha256')}
        declared=read(SOURCE.parent/'source-files.json')
        for row in declared:
            path=SOURCE/row['workspace_path'];assert path.resolve().is_relative_to(SOURCE)and record(path)=={k:row[k]for k in('bytes','sha256')}
        sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner')]
        import shared_m4_physical_source as generator
        generated=generator.files(lambda n:(SOURCE/n).read_bytes());assert len(generated)==81
        for name,body in generated.items():
            path=SOURCE.parent/'published'/name;assert path.read_bytes()==body
            published=subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',m['generated_bin_commit']+':'+name[4:]],creationflags=0x08000000)
            assert published==body,'published_config_bytes:'+name
        assert all(source_closure(p)==before[str(p)]for p in(SDK,ACTIVE))
        state.update(complete=True,source_tests_passed=14,actual_translation_units_syntax_checked=1,CPP_namespace_files=614,
            generated_and_published_configs=81,new_physical_cases_declared=80,generated_bin_commit=m['generated_bin_commit'],
            original_source03_failure_preserved=True,unknown_auxiliary_image_not_inferred=True,compiled_SDKs_unchanged=True,source_projection_unchanged=True)
        dest=OUT/'files';assert not dest.exists();dest.mkdir();pairs=[(OWN/'source.json','completed-reader-manifest')]
        for attempt in('01','02','03'):
            pairs.extend([(C/f'shared-m4-280-source-{attempt}/source.json','source'+attempt+'-manifest'),
                (C/f'shared-m4-280-source-qualification-{attempt}/result.json','source'+attempt+'-negative'),
                (C/f'shared-m4-280-source-owner-{attempt}/result.json','source'+attempt+'-owner-negative'),
                (DATA/f'Reviews/shared-m4-280-source-owner-{attempt}/result.json','source'+attempt+'-closed-job')])
        pairs.extend([(DATA/'Reviews/shared-m4-280-source-checks-02/checks.json','source14-checks'),(DATA/'Reviews/shared-m4-280-source-checks-02/result.json','source14-job'),
            (DATA/'Reviews/shared-m4-280-syntax-02/syntax.json','syntax02-before-compiler-refusal'),(DATA/'Reviews/shared-m4-280-syntax-02/result.json','syntax02-closed-job'),
            (syntax_path,'syntax03-complete'),(syntax_path.with_name('result.json'),'syntax03-original-closed-job'),
            (SOURCE.parent/'source-files.json','source03-exact-inventory'),(SOURCE.parent/'published'/generator.OUTPUT/'index.json','published-index'),
            (C/'shared-m4-280-completed-admission-01/result.json','readback01-owner-negative'),
            (DATA/'Reviews/shared-m4-280-completed-readback-01/verification.json','readback01-negative'),
            (DATA/'Reviews/shared-m4-280-completed-readback-01/result.json','readback01-closed-job')])
        records=[];total=0
        for path,label in pairs:
            read(path);body=path.read_bytes();assert len(body)<=1024**2;total+=len(body);assert total<=8*1024**2
            target=dest/(label+'.json');target.write_bytes(body);assert record(path)==record(target);records.append(dict(name=target.name,original_path=str(path),**record(target)))
        proof=dest/'completed-source-admission.json';save(proof,dict(state,finished=True));records.append(dict(name=proof.name,original_path='bounded_source_admission',**record(proof)))
        save(dest/'transport-manifest.json',dict(kind='axone_shared_m4_completed_transport',complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),files=records,models_executed=False))
        state.update(receipt_files=len(records),receipt_bytes=total+proof.stat().st_size,transport_manifest=record(dest/'transport-manifest.json'))
    except Exception:state.update(complete=False,error=traceback.format_exc())
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_shared_m4_completed_readback_owner',finished=False,complete=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1800)as owned:job=owned.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof;assert natural(job)and proof['finished']and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
