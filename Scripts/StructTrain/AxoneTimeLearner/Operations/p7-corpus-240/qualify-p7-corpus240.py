"""Published source projection, independent corpus readback and C++ helper checks."""
import ast,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'p7-corpus240-source-01';out=CTL/'p7-corpus240-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):return json.loads(Path(path).read_bytes())
def record(path):return dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def natural(job):return job.get('execution')=='completed'and job.get('validity')=='valid'and type(job.get('returncode'))is int and job['returncode']==0 and job.get('all_processes_closed')is True and job.get('descendants_terminated')is False
state=dict(kind='axone_P7_corpus_fidelity_qualification',finished=False,complete=False,models_executed=False,source_projection_is_not_compiled_SDK=True,stages=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);manifest=read(OWN/'source.json');cache=Path(r'C:\Projects\nmsdk-axone-timelearner')
    for r in manifest['packs']:
        path=OWN/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/('Bin'if r['repository']=='Bin'else'')),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    trees={}
    for repository,commit in [('root',manifest['producer_source_commit']),('Bin',manifest['bin_commit'])]:
        raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',str(cache/('Bin'if repository=='Bin'else'')),'ls-tree','-r',commit],creationflags=0x08000000)
        trees[repository]={line.split(b'\t',1)[1].decode():line.split(b'\t',1)[0].split()[2].decode()for line in raw.splitlines()}
    assert trees['root']['Bin']==manifest['bin_commit']
    source=out/'source';source.mkdir()
    for r in manifest['files']:
        relative=r['projection_path'];assert '\\'not in relative and ':'not in relative and not relative.startswith('/')and all(p not in('','..','.')for p in relative.split('/'))
        raw=(OWN/'payload'/relative).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r['git_blob']==trees[r['repository']][r['workspace_path']]
        if relative.endswith('.py'):ast.parse(raw,filename=relative)
        destination=source/relative;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(raw)
    assert (source/'Scripts/StructTrain/AxoneTimeLearner/Operations/p7-corpus-240/qualify-p7-corpus240.py').read_bytes()==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    state.update(producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],source_files_verified=len(manifest['files']));save()
    operations=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/p7-corpus-240'
    specs=[('run-p7-corpus240-source-tests.py','source-tests',2*1024**3,1200),('audit-p7-corpus240-real-parents.py','real-parents',1024**3,900),('run-p7-corpus240-cpp.py','cpp',1024**3,900)]
    for entry,label,memory,wall in specs:
        with OwnedWorker(python=sys.executable,entry=operations/entry,arguments=[],output=DATA/'Reviews'/('p7-corpus240-'+label+'-owner-01'),memory_bytes=memory,maximum_processes=16,maximum_wall_seconds=wall)as worker:job=worker.wait()
        state['stages'].append(dict(stage=label,owned_job=job,naturally_closed=natural(job)));save()
    tests=read(DATA/'Reviews/p7-corpus240-source-tests-owner-01/source-tests.json')
    actual=read(DATA/'Reviews/p7-corpus240-real-parents-01/result.json');cpp=read(DATA/'Reviews/p7-corpus240-cpp-01/result.json')
    assert all(r['naturally_closed']for r in state['stages'])
    assert tests['tests_expected']==tests['tests_run']and tests['tests_run']>0 and tests['failures']==tests['errors']==tests['skipped']==0
    assert actual['finished']is True and actual['complete']is True and len(actual['cases'])==60 and actual['all_five_spans_verified']is True
    assert cpp['finished']is True and cpp['complete']is True and cpp['probe']['actual_source_batches_checked']==270 and cpp['models_created']==0
    assert source_closure(SDK)==before
    state.update(complete=True,source_tests_passed=tests['tests_run'],actual_parent_corpora=60,CPP_checks_passed=cpp['probe']['checks_passed'],
        CPP_source_batches=270,canonical_native_copies=actual['canonical_native_copies'],reformatted_native_copies=actual['reformatted_native_copies'],
        compiled_source_unchanged=True,P7_native_binding_and_CPP_runtime_integration_accepted=False,
        results={label:dict(path=str(path),**record(path))for label,path in [('tests',DATA/'Reviews/p7-corpus240-source-tests-owner-01/source-tests.json'),
            ('actual',DATA/'Reviews/p7-corpus240-real-parents-01/result.json'),('cpp',DATA/'Reviews/p7-corpus240-cpp-01/result.json')]})
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
