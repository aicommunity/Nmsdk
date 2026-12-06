"""Read completed286/94 and syntax outputs without rerunning tests or compilers."""
import hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def files(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
def worker():
    out=Path.cwd();state=dict(kind='axone_P7_completed_handoff_source_readback',finished=False,complete=False,models_executed=False,
        Python286_repeated=False,CPP94_repeated=False,compiler_or_probe_executed=False,original04_owner_promoted=False,
        full_runtime_accepted=False,P7_scientific_admitted=False)
    save(out/'verification.json',state)
    try:
        owner=CTL/'authority-handoff251-qualification-04/result.json';o=read(owner)
        source=owner.parent/'source';declaration=owner.parent/'source-files.json';declared=read(declaration)
        assert o['finished']is True and o['complete']is False and o['source_files_verified']==779
        assert o['Python286_repeated']is False and o['Python286_source_inputs_unchanged']is True
        assert [r['stage']for r in o['stages']]==['tests_reused_from03','cpp']and natural(o['stages'][0]['owned_job'])
        job=o['stages'][1]['owned_job'];assert job['execution']=='descendants_remaining'and job['validity']=='valid'and job['returncode']==0
        assert job['all_processes_closed']is True and job['descendants_terminated']is True
        assert job['job_name']==r'Local\AxoneWorker-1481d7e4-53bc-4744-8c9e-e98d761fb569'and job['process_times']['creation_filetime']=='134410047522387138'
        assert job['job_pids_after_main_signal']==job['descendants_at_main_exit']==[5776]
        tests=DATA/'Reviews/authority-handoff251-tests-03/source-tests.json';t=read(tests)
        assert t['tests_expected']==t['tests_run']==286 and t['failures']==t['errors']==t['skipped']==0
        assert t['models_executed']is False and t['actual_successor_provenance_checked']is True and t['actual_incomplete_P6_gate_rejected']is True
        cpp=DATA/'Reviews/authority-handoff251-cpp-04/cpp.json';c=read(cpp)
        assert c['finished']is True and c['complete']is True and c['models_created']==0 and c['P7_native_binding_admitted']is False
        assert c['full_SDK_compiled']is False and c['actual_canonical_translation_unit_syntax_checked']is True
        assert [(r['label'],r['returncode'])for r in c['commands']]==[('schema2-compile',0),('actual-canonical-TU-syntax',0)]
        assert c['probe_returncode']==0 and c['probe']['checks_passed']==len(c['probe']['checks'])==94
        assert c['probe']['schema2_batches_checked']==540 and c['probe']['actual_retained_parents']==10
        assert c['probe']['models_created']==0 and c['probe']['P7_native_binding_admitted']is False
        assert Path(c['probe']['loaded_qt_core'])==Path(r'C:\Qt\5.15.2\msvc2019_64\bin\Qt5Core.dll')
        assert record(cpp.parent/'artifacts/retained-parent.exe')==c['probe_executable']
        assert record(Path(r'C:\Projects\nmsdk-axone-builds\3cafcc70-retained-p7-release-01\CMakeCache.txt'))==c['cache']
        assert record(Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe'))==c['compiler']
        assert files(source)==declared and len(declared)==779
        before=source_closure(SDK);active_before=source_closure(ACTIVE)
        assert before['root']['head']=='20be168983d99ed3a1517943ec36f2f02ca3a644'
        assert active_before['root']['head']=='3cafcc704788a8d29f092c2e701ffaea7d4c82a4'
        assert all(v['status']==''and ('recorded_gitlink'not in v or v['recorded_gitlink']==v['head'])for closure in(before,active_before)for v in closure.values())
        sys.path[:0]=[str(source/'Scripts/StructTrain/AxoneTimeLearner'),str(source)]
        import distributed_main_completion as completed
        actual=completed.authority_evidence(completed.read(CTL/completed.QUEUE_CONTROL));assert actual==t['actual_authority_evidence_records']
        try:completed.prerequisites()
        except ValueError as exc:assert str(exc)=='distributed_main_completion_full_main_queue_not_closed'
        else:raise AssertionError('unclosed real P6 unexpectedly admitted')
        assert files(source)==declared and source_closure(SDK)==before and source_closure(ACTIVE)==active_before
        refs=[dict(path=str(p),**record(p))for p in(owner,declaration,tests,cpp,cpp.parent/'result.json')]
        state.update(complete=True,Python_tests_passed=286,schema2_CPP_checks=94,schema2_batches_checked=540,actual_retained_parents=10,
            actual_canonical_translation_unit_syntax_checked=True,compiled_SDKs_unchanged=True,source_projections_unchanged=True,
            actual_successor_provenance_checked=True,actual_incomplete_P6_gate_rejected=True,original04_failure_preserved=True,
            unknown_auxiliary_identities_not_inferred=True,original_CPP_job=job,evidence=refs,
            scope='Completed source checks and syntax only; original CPP owner remains negative and no Native is attested')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'verification.json',state);return 0 if state['complete']else 1
def main():
    config=read(CTL/'p7-handoff256-source-01/source.json');own=Path(__file__);assert record(own)==config['entry_record']
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    pack=CTL/config['pack']['name'];assert record(pack)=={k:config['pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner','index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    raw=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',config['producer_source_commit']+':'+config['workspace_path']],creationflags=0x08000000)
    assert own.read_bytes().replace(b'\r\n',b'\n')==raw
    out=CTL/'authority-handoff251-completed-readback-01';assert not out.exists();out.mkdir()
    state=dict(kind='axone_P7_completed_handoff_source_readback_owner',finished=False,complete=False,models_executed=False,
        compiler_or_probe_executed=False,producer_source_commit=config['producer_source_commit']);save(out/'result.json',state)
    try:
        review=DATA/'Reviews/p7-handoff256-completed-readback-01'
        with OwnedWorker(python=sys.executable,entry=own,arguments=['--worker'],output=review,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1200)as w:job=w.wait()
        state['stages']=[dict(stage='completed_readback',owned_job=job,naturally_closed=natural(job))];save(out/'result.json',state);assert natural(job)
        r=read(review/'verification.json');assert r['finished']is True and r['complete']is True
        for key in('Python_tests_passed','schema2_CPP_checks','Python286_repeated','actual_canonical_translation_unit_syntax_checked','compiled_SDKs_unchanged','source_projections_unchanged'):state[key]=r[key]
        state.update(complete=True,readback_record=dict(path=str(review/'verification.json'),**record(review/'verification.json')),
            original04_failure_preserved=True,full_runtime_accepted=False,P7_scientific_admitted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
