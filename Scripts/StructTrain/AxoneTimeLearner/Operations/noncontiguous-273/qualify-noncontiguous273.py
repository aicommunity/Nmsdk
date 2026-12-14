"""Qualify read-only partial analysis and generate its exact execution config."""
import ast,hashlib,importlib.util,json,os,socket,subprocess,sys,traceback
from pathlib import Path
from types import SimpleNamespace
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'noncontiguous273-source-02';OUT=C/'noncontiguous273-source-qualification-02';REVIEW=DATA/'Reviews/noncontiguous273-source-qualification-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def ref(path):return dict(path=str(path),**record(path))
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def inventory(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def git(repository,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),*args],creationflags=0x08000000)

def worker():
    assert not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_noncontiguous273_source_qualification',finished=False,complete=False,models_executed=False,
        scientific_numeric_reading_executed=False,tests_passed=0)
    def update():save(OUT/'result.json',state)
    update()
    try:
        manifest=read(OWN/'source.json')
        for key,repository in (('root_pack',CACHE),('bin_pack',CACHE/'Bin')):
            pack=manifest[key];path=C/pack['name'];assert record(path)=={k:pack[k]for k in('bytes','sha256')}
            with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0,done.stderr.decode(errors='replace')
        assert Path(__file__).read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',manifest['producer_commit']+':'+manifest['entry_workspace_path'])
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'
        source=OUT/'source';source.mkdir()
        for row in manifest['files']:
            raw=git(CACHE,'show',manifest['producer_commit']+':'+row['workspace_path']);ast.parse(raw,filename=row['workspace_path'])
            target=source/Path(row['workspace_path']).name;target.write_bytes(raw)
            assert record(target)=={k:row[k]for k in('bytes','sha256')}
        dependencies=manifest['dependencies']
        for row in dependencies.values():assert record(row['path'])=={k:row[k]for k in('bytes','sha256')}
        original=Path(dependencies['prefix_original']['path']).read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha1(b'blob '+str(len(original)).encode()+b'\0'+original).hexdigest()=='5c4ab7908c3c3d6d87213e0b734d09668653a017'
        current=(source/'noncontiguous_main_evaluation_audit.py').read_bytes()
        for first,last in ((b'        raw=codec.payload',b'        is_cal=phase'),(b'        measured.update',b'    return dict(kind=')):
            assert original[original.index(first):original.index(last)]==current[current.index(first):current.index(last)],'shared_numeric_checks_changed'
        recipe=read(OWN/'protocol.json')
        assert (OWN/'protocol.json').read_bytes().replace(b'\r\n',b'\n')==git(CACHE/'Bin','show',manifest['bin_commit']+':'+manifest['protocol_path'])
        assert recipe['source_tests_required']==30 and recipe['ordinals']==[62]and recipe['new_native_execution_allowed']is False
        forensic_path=C/'noncontiguous273-csv-forensic-owner-01/result.json';forensic=read(forensic_path)
        assert forensic['finished']and forensic['complete']and natural(forensic['owned_job'])
        evidence=forensic['verification'];assert evidence['models_executed']is False and evidence['checked_files']==214 and evidence['valid_format_files']==212
        assert [row['id']for row in evidence['invalid']]==['test182','test190']
        assert [(row['id'],row['raw_bytes'],row['trace_record']['raw_sha256'])for row in evidence['invalid']]==[(row['id'],row['raw_bytes'],row['raw_sha256'])for row in recipe['known_rejected_traces']]
        projection=inventory(source)
        with OwnedWorker(python=sys.executable,entry=source/'run-noncontiguous273-tests.py',arguments=[],
            output=DATA/'Reviews/noncontiguous273-source-tests-02',memory_bytes=1024**3,maximum_processes=12,maximum_wall_seconds=1800)as owned:job=owned.wait()
        state['test_owned_job']=job;update();tests=read(DATA/'Reviews/noncontiguous273-source-tests-02/tests.json');state['tests']=tests;update()
        assert natural(job)and tests['complete']and tests['tests_run']==30 and tests['actual_original_rejected_bytes_checked']and tests['original_prefix_policy_unchanged']
        previous_path=C/'g06-prefix265-owner-04/result.json';previous=read(previous_path)
        assert previous['finished']and not previous['complete'];old=next(row for row in previous['readings']if row['ordinal']==62)
        assert old['owned_job']['all_processes_closed']and old['analysis_complete']is False
        prior_path=C/'noncontiguous273-numeric-owner-01/result.json';prior=read(prior_path)
        assert prior['finished']and prior['complete']is False and len(prior['readings'])==1
        preserved=prior['readings'][0];assert preserved['owned_job']['all_processes_closed']and preserved['analysis_complete']is False
        old_adapter=C/'noncontiguous273-source-qualification-01/source/noncontiguous_analysis_archive.py'
        old_config=read(C/'noncontiguous273-source-qualification-01/execution-config.json')
        assert record(old_adapter)=={k:old_config['dependencies']['analysis_seal'][k]for k in('bytes','sha256')}
        old_spec=importlib.util.spec_from_file_location('noncontiguous273_preserved_v1_archive',old_adapter)
        old_seal=importlib.util.module_from_spec(old_spec);old_spec.loader.exec_module(old_seal)
        import contextlib,io
        with contextlib.redirect_stdout(io.StringIO()):old_seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            verify_pointer=Path(preserved['pointer']['path']),maximum_bytes=67108864,maximum_files=10000))
        deps={key:row for key,row in dependencies.items()if key!='prefix_original'}
        for key,name in (('partial','noncontiguous_main_evaluation_audit.py'),('analysis_seal','noncontiguous_analysis_archive.py')):
            deps[key]=ref(source/name)
        driver='Scripts/StructTrain/AxoneTimeLearner/Operations/noncontiguous-273/audit-g06-noncontiguous273.py'
        config=dict(producer_commit=manifest['producer_commit'],bin_commit=manifest['bin_commit'],workspace_path=driver,
            protocol_path=manifest['protocol_path'],entry_record=record(source/Path(driver).name),root_pack=manifest['root_pack'],
            bin_pack=manifest['bin_pack'],dependencies=deps,recipe=recipe,ordinals=[62],attempt_suffix=2,
            owner_name='noncontiguous273-numeric-owner-02',failed_reader_owner=ref(previous_path),
            previous_noncontiguous_owner=ref(prior_path),source_forensic_owner=ref(forensic_path),
            source_qualification_owner=str(C/'noncontiguous273-source-owner-02/result.json'))
        target=OUT/'execution-config.json';save(target,config)
        assert source_closure(SDK)==before and all(record(row['path'])=={k:row[k]for k in('bytes','sha256')}for row in dependencies.values())
        assert inventory(source)==projection;save(OUT/'source-files.json',projection)
        state.update(complete=True,producer_commit=manifest['producer_commit'],tests_passed=30,shared_numeric_checks_unchanged=True,
            original_prefix_source_unchanged=True,compiled_source_unchanged=True,source_projection_unchanged=True,
            execution_config=ref(target),phase='publish_exact_config_in_Bin_before_numeric_reading')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1

def main():
    manifest=read(OWN/'source.json');assert record(Path(__file__))==manifest['entry_record']
    out=C/'noncontiguous273-source-owner-02';assert not out.exists();out.mkdir()
    state=dict(kind='axone_noncontiguous273_bounded_source_owner',finished=False,complete=False,models_executed=False)
    save(out/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,
            memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=3600)as owned:job=owned.wait()
        state['owned_job']=job;save(out/'result.json',state);proof=read(OUT/'result.json');state['qualification']=proof
        assert natural(job)and proof['finished']and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1

if __name__=='__main__':
    assert sys.argv[1:]in ([],['--worker'])
    raise SystemExit(worker()if sys.argv[1:]else main())
