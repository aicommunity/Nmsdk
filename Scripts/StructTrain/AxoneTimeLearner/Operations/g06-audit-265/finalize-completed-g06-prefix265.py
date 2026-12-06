"""Archive an already completed numeric audit without reading its samples again."""
import ast,contextlib,hashlib,importlib.util,io,json,os,socket,subprocess,sys,traceback,unittest
from pathlib import Path
from types import SimpleNamespace
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
CONFIG=C/'g06-prefix265-finalize-source-01/source.json';OUT=C/'g06-prefix265-completed-finalization-01'
REVIEW=DATA/'Reviews/main-g06-prefix265-completed-finalization-01';ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
sys.path[:0]=[str(SDK)];os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def inputs(config):
    assert record(Path(__file__))==config['entry_record']
    for row in config['inputs'].values():assert record(row['path'])=={k:row[k]for k in('bytes','sha256')}
def worker(config):
    state=dict(kind='axone_completed_g06_prefix_archive_registration',complete=False,finished=False,
        models_executed=False,numeric_audit_repeated=False,original_result_modified=False,original_owner_promoted=False)
    def update():save(Path.cwd()/'verification.json',state)
    update()
    try:
        inputs(config);adapter=load('g06_actual_numeric_format',C/'partial-numeric-archive265.py')
        tests=load('g06_actual_numeric_format_tests',C/'test-partial-numeric-archive265.py')
        stream=io.StringIO();result=unittest.TextTestRunner(stream=stream).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        state['unit_checks']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped));update()
        assert result.testsRun==10 and result.wasSuccessful()and not result.skipped,stream.getvalue()
        owner=read(config['inputs']['owner']['path']);assert owner['finished']and not owner['complete']and owner['ordinals']==[60]
        rows=owner['readings'];assert len(rows)==1 and rows[0]['ordinal']==60;row=rows[0];job=row['owned_job']
        assert natural(job)and job==read(config['inputs']['job']['path'])
        output=Path(row['output']);assert output==DATA/'Experiments/main-g06-prefix265-060-02'
        audit=read(output/'result.json');status=adapter.validate(audit)
        assert audit['case_id']==row['case_id']and audit['actual_windows']==198 and audit['actual_samples']==5940198
        assert audit['producer_commit']=='09b66fabbf460a35c378266d4e8b3a95022d1a1d'
        request=read(config['inputs']['request']['path']);source=read(config['inputs']['source_manifest']['path'])
        assert request['entry']==dict(path=str(C/'audit-g06-prefix265-02.py'),size=source['entry_record']['bytes'],sha256=source['entry_record']['sha256'])
        assert request['arguments']==['--config',str(C/'g06-prefix265-source-02/source.json'),'--worker','60','--output',str(output)]
        assert source['ordinals']==[60]and source['producer_commit']==audit['producer_commit']
        pointer=DATA/'Seals'/output.name/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):
            if not pointer.exists():adapter.seal(SimpleNamespace(data_root=DATA,archive_id=ARCHIVE,attempt=output,role='analysis',seal_id=output.name,maximum_bytes=64*1024**2,maximum_files=10000))
            adapter.verify(SimpleNamespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=pointer,maximum_bytes=64*1024**2,maximum_files=10000))
        proof=read(pointer);assert proof['status']==status and proof['status']['analysis_complete']is True
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        original=read(DATA/'NativeChecks/peer-main-b80d969b-060-01/main-condition.json')
        pool=DiskCapacity(original['capacity_policy']['registry_directory'])
        state['capacity_commit']=pool.commit_analysis_closed(read(row['ticket_path'])['token'],proof,job)
        inputs(config)
        state.update(complete=True,source_producer_commit=config['producer_commit'],actual_windows=198,actual_samples=5940198,
            pointer=dict(path=str(pointer),**record(pointer)),original_numeric_result_record=config['inputs']['result'],
            original_numeric_owned_job=job,complete_Test_attested=False,native_execution_verified=False,classification_attested=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
def main():
    config=read(CONFIG);inputs(config)
    if sys.argv[1:]==['--worker']:return worker(config)
    assert not sys.argv[1:]and not OUT.exists()
    for key,repo in(('root_pack',CACHE),('bin_pack',CACHE/'Bin')):
        value=config[key];path=C/value['name'];assert path.name==value['name']and record(path)=={k:value[k]for k in('bytes','sha256')}
        with path.open('rb')as stream:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
    assert Path(__file__).read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output([str(GIT),'-C',str(CACHE),'show',config['producer_commit']+':'+config['workspace_path']],creationflags=0x08000000)
    registration=json.loads(subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',config['bin_commit']+':'+config['registration_path']],creationflags=0x08000000))
    assert registration['kind']=='axone_partial_numeric_analysis_archive_registration'and not registration['runtime_execution_allowed']
    assert registration['schema_kind']=='axone_retained_partial_window_numeric_identity_audit'
    assert {k:config['inputs']['adapter'][k]for k in('bytes','sha256')}==registration['adapter_record']
    OUT.mkdir();state=dict(kind='axone_g06_completed_prefix_finalization_owner',complete=False,finished=False,models_executed=False,numeric_audit_repeated=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=3600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state)
        proof=read(REVIEW/'verification.json');state['verification']=proof;assert natural(job)and proof['complete']and proof['finished']
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
