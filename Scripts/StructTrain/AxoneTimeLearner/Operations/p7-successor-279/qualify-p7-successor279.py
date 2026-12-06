"""Bound the P7 consumer update; frozen SDKs and the live queue are read only."""
import ast,hashlib,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');OLD=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
BASE=C/'authority-handoff251-qualification-04/source';OWN=C/'p7-successor279-source-02';OUT=C/'p7-successor279-source-qualification-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def inventory(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def worker():
    assert not OUT.exists();OUT.mkdir();state=dict(kind='axone_P7_successor279_source_qualification',finished=False,complete=False,models_executed=False,P7_scientific_admitted=False)
    def update():save(OUT/'result.json',state)
    update()
    try:
        m=read(OWN/'source.json');before={str(p):source_closure(p)for p in(SDK,OLD)};base_before=inventory(BASE)
        assert base_before==read(BASE.parent/'source-files.json')
        original=read(BASE.parent/'result.json');assert original['finished']and original['complete']is False
        accepted=read(DATA/'Reviews/p7-handoff256-completed-readback-01/verification.json')
        owner256=read(C/'authority-handoff251-completed-readback-01/result.json')
        assert accepted['finished']and accepted['complete']and accepted['Python_tests_passed']==286 and accepted['original04_failure_preserved']and not accepted['compiler_or_probe_executed']
        assert owner256['finished']and owner256['complete']and all(natural(stage['owned_job'])for stage in owner256['stages'])
        assert owner256['readback_record']==dict(path=str(DATA/'Reviews/p7-handoff256-completed-readback-01/verification.json'),**record(DATA/'Reviews/p7-handoff256-completed-readback-01/verification.json'))
        assert all(record(row['path'])=={k:row[k]for k in('bytes','sha256')}for row in accepted['evidence'])
        pack=C/m['pack']['name'];assert record(pack)=={k:m['pack'][k]for k in('bytes','sha256')}
        with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        source=OUT/'source';shutil.copytree(BASE,source)
        for row in m['files']:
            raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',m['root_commit']+':'+row['workspace_path']],creationflags=0x08000000);ast.parse(raw)
            target=source/row['workspace_path'];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            assert record(target)=={k:row[k]for k in('bytes','sha256')}
        own=next(r for r in m['files']if Path(r['workspace_path']).name==Path(__file__).name)
        assert record(__file__)=={k:own[k]for k in('bytes','sha256')}
        projected=inventory(source);save(OUT/'source-files.json',projected)
        sys.path[:0]=[str(source/'Scripts/StructTrain/AxoneTimeLearner'),str(source)]
        import distributed_main_completion as c
        import technical_queue_provenance as technical
        queue=c.read(C/c.QUEUE_CONTROL);records=c.authority_evidence(queue)
        assert len(records)==19
        documents=[read(r['path'])for r in records]
        fixture=dict(queue=queue,documents=documents,records=records,source_fixture_only=True,scientific_matrix_complete=False)
        save(OUT/'fixture.json',fixture);assert (OUT/'fixture.json').stat().st_size<=1024**2
        state.update(root_commit=m['root_commit'],base_projection=str(BASE),source_projection_is_not_SDK=True,source_files_verified=len(projected),phase='source_and_recipe_tests');update()
        with OwnedWorker(python=sys.executable,entry=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/p7-successor-279/check-p7-successor279.py',arguments=['--source',str(source),'--fixture',str(OUT/'fixture.json')],
            output=DATA/'Reviews/p7-successor279-source-tests-02',memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as owned:job=owned.wait()
        state['test_owned_job']=job;update();tests=read(DATA/'Reviews/p7-successor279-source-tests-02/checks.json');state['tests']=tests;update()
        assert natural(job)and tests['complete']and tests['failures']==tests['errors']==tests['skipped']==0 and tests['modules']['test_technical_queue_provenance']==20
        observed=c.read(C/c.QUEUE_CONTROL);actual=c.authority_evidence(observed);assert actual==records
        try:c.prerequisites()
        except ValueError as exc:assert str(exc)=='distributed_main_completion_full_main_queue_not_closed'
        else:raise AssertionError('incomplete_P6_admitted')
        protocol=dict(kind='axone_P7_technical_authority_source_protocol',schema_version=1,producer_root=m['root_commit'],
            runtime_execution_allowed=False,models_executed=False,P7_scientific_admitted=False,full_numeric_260_still_required=True,
            original_310_parent_matrix_unchanged=True,original_16740_batches_unchanged=True,Native_controls_1_then10_still_required=True,
            queue_control=str(C/c.QUEUE_CONTROL),authority_implementation=technical.IMPLEMENTATION,authority_evidence_records=records,
            full_P7_control_input_count=21,Python_source_tests=tests['modules'],source_projection=str(source),source_projection_is_not_SDK=True)
        path=OUT/'published/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-technical-authority-source-v1.json';path.parent.mkdir(parents=True);save(path,protocol)
        assert all(source_closure(p)==before[str(p)]for p in(SDK,OLD))and inventory(BASE)==base_before and inventory(source)==projected
        state.update(complete=True,tests_passed=tests['tests_run'],actual_authority_evidence_records=records,actual_incomplete_P6_rejected=True,
            compiled_SDKs_unchanged=True,base_and_projection_unchanged=True,scientific_queue_modified=False,Native_controls_repeated=False,
            generated_protocol=dict(path=str(path),**record(path)),phase='consumer_source_accepted_full_P6_and_P7_runtime_still_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];m=read(OWN/'source.json');r=next(r for r in m['files']if Path(r['workspace_path']).name==Path(__file__).name)
    assert record(__file__)=={k:r[k]for k in('bytes','sha256')}
    out=C/'p7-successor279-source-owner-02';assert not out.exists();out.mkdir();state=dict(kind='axone_P7_successor279_bounded_source_owner',finished=False,complete=False,models_executed=False);save(out/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=DATA/'Reviews/p7-successor279-source-owner-02',
            memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=3600)as owned:job=owned.wait()
        state['owned_job']=job;save(out/'result.json',state);proof=read(OUT/'result.json');state['qualification']=proof
        assert natural(job)and proof['finished']and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
