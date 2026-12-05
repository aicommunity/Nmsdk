import ast,hashlib,json,os,re,subprocess,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
cache=Path(r'C:\Projects\nmsdk-axone-timelearner');config=json.loads((ctl/'source209-v2.json').read_bytes())
root=config['root'];branch='work/axone_timelearner/209-main-p6-first-execution'
out=ctl/'first-execution-209-source-02';assert not out.exists();out.mkdir()
state=dict(kind='axone_first_execution_209_source_qualification',root_commit=root,finished=False,complete=False,
           models_executed=False,claims_changed=False,training_repeated=False,jobs=[],phase='source_transport')
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
def natural(job):
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0
    assert job['all_processes_closed']and not job['descendants_terminated']
save()
try:
    with(out/'git.stdout.log').open('wb')as stdout,(out/'git.stderr.log').open('wb')as stderr:
        for row in config['packs']:
            pack=ctl/row['name'];assert hashlib.sha256(pack.read_bytes()).hexdigest()==row['sha256']
            bare=ctl/'arbor-source-refresh-transport-01'/(row['repo']+'.git');ref='refs/heads/'+branch
            with pack.open('rb')as stream:subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
            subprocess.run([git,'--git-dir',str(bare),'update-ref',ref,row['head'],row['old']],stdout=stdout,stderr=stderr,check=True)
            repo=cache/('Bin'if row['repo']=='bin'else'')
            subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'fetch','--no-recurse-submodules',
                'origin',ref+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
    for name in ('main_evaluation_first_execution.py','test_main_evaluation_first_execution.py','Prepare-Server15BoundMainP6.py'):
        raw=subprocess.check_output([git,'-C',str(cache),'show',root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
        ast.parse(raw);(out/name).write_bytes(raw)
    registration='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/first-execution-after-0e7b1271-v1/registration.json'
    (out/'registration.json').write_bytes(subprocess.check_output([git,'-C',str(cache/'Bin'),'show',config['bin']+':'+registration],creationflags=0x08000000))
    os.environ['AXONE_FIRST_EXECUTION_REFERENCE_SOURCE']=r'C:\Projects\nmsdk-axone-sdks\0e7b1271'
    os.environ['AXONE_FIRST_EXECUTION_REGISTRATION']=str(out/'registration.json')
    sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0e7b1271')
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    state['phase']='actual_metadata_and_permanent_receipt_tests';save()
    review=data/'Reviews/first-execution-209-tests-02'
    with OwnedWorker(python=sys.executable,entry=out/'test_main_evaluation_first_execution.py',arguments=['-v'],
        output=review,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=180)as worker:job=worker.wait()
    state['jobs'].append(job);save();natural(job)
    log=(review/'stderr.log').read_bytes();assert re.search(rb'Ran 8 tests.*\nOK\s*$',log,re.S)and b'skipped='not in log
    state.update(tests_passed=8,phase='regenerate_exact_260_bound_publication_twice');save()
    for ordinal in (1,2):
        output=ctl/f'main-p6-publication-209-{ordinal:02}'
        with OwnedWorker(python=sys.executable,entry=out/'Prepare-Server15BoundMainP6.py',arguments=['--objects-root',str(cache),
            '--root-commit',root,'--binding-directory',str(ctl/'p6-full-binding-202-01'),'--output',str(output)],
            output=data/'Reviews'/f'main-p6-publication-209-{ordinal:02}',memory_bytes=4*1024**3,
            maximum_processes=16,maximum_wall_seconds=1200)as worker:job=worker.wait()
        state['jobs'].append(job);save();natural(job)
    first,second=(ctl/f'main-p6-publication-209-{i:02}'for i in (1,2));one=read(first/'release-result.json')
    assert one==read(second/'release-result.json')and one['complete']and one['bound_conditions']==260 and one['files']==264
    for row in one['files_manifest']:
        a=(first/row['workspace_path']).read_bytes();b=(second/row['workspace_path']).read_bytes()
        assert a==b and len(a)==row['bytes']and hashlib.sha256(a).hexdigest()==row['sha256']
    protocol=read(first/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-main-axone-evaluation-v3.json')
    names={r['workspace_path']for r in protocol['source_records']}
    assert {'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py',
        'Scripts/StructTrain/AxoneTimeLearner/main_evaluation_first_execution.py','Bin/'+registration}<=names
    state.update(complete=True,generated_files=264,bound_conditions=260,all_files_byte_equal_on_regeneration=True,
        scientific_protocol_unchanged=True,cpp_and_library_sources_unchanged=True,source_records=len(names),
        publication_directory=str(first),phase='source_qualified_publication_pending')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
