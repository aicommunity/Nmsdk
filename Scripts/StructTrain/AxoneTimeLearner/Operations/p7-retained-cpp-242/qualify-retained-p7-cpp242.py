"""Qualify genuine schema2 C++ documents and preserved schema1 contracts."""
import ast,hashlib,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'p7-retained-cpp242-source-01';out=CTL/'p7-retained-cpp242-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def natural(job):return job.get('execution')=='completed'and job.get('validity')=='valid'and job.get('returncode')==0 and job.get('all_processes_closed')is True and job.get('descendants_terminated')is False
state=dict(kind='axone_retained_P7_CPP_source_qualification',finished=False,complete=False,models_executed=False,source_projection_is_not_compiled_SDK=True,stages=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);prior=read(CTL/'p7-retained-python241-qualification-01/result.json');assert prior['finished']is True and prior['complete']is True and prior['source_tests_passed']==212
    base=CTL/'p7-retained-python241-qualification-01/source';base_records={p.relative_to(base).as_posix():record(p)for p in base.rglob('*')if p.is_file()}
    manifest=read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')};repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if'bin'in r['name']else'')
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    source=out/'source';shutil.copytree(base,source)
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')}
        if r['name'].endswith('.py'):ast.parse(raw,filename=r['name'])
        repo=Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if r['repository']=='Bin'else'');commit=manifest['bin_commit']if r['repository']=='Bin'else manifest['producer_source_commit']
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',str(repo),'show',commit+':'+r['workspace_path']],creationflags=0x08000000)
        assert raw.replace(b'\r\n',b'\n')==published;path=source/r['projection_path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(published)
    protocol=read(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-retained-parent-CPP-runtime-source-v1.json')
    assert protocol['Python_source_tests_expected']==242 and protocol['schema1_CPP_checks']==39 and protocol['schema2_CPP_checks']==64 and protocol['runtime_execution_allowed']is False
    operations=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/p7-retained-cpp-242'
    for entry,label,memory,wall in [('run-retained-p7-cpp242-source-tests.py','source-tests',2*1024**3,1200),('run-retained-p7-cpp242.py','cpp',1024**3,1200)]:
        with OwnedWorker(python=sys.executable,entry=operations/entry,arguments=[],output=DATA/'Reviews'/('p7-retained-cpp242-'+label+'-owner-01'),memory_bytes=memory,maximum_processes=16,maximum_wall_seconds=wall)as worker:job=worker.wait()
        state['stages'].append(dict(stage=label,owned_job=job,naturally_closed=natural(job)));save()
    tests_path=DATA/'Reviews/p7-retained-cpp242-source-tests-owner-01/source-tests.json';tests=read(tests_path);cpp_path=DATA/'Reviews/p7-retained-cpp242-01/result.json';cpp=read(cpp_path)
    assert all(r['naturally_closed']for r in state['stages'])and tests['tests_run']==242 and tests['failures']==tests['errors']==tests['skipped']==0 and tests['actual_incomplete_P6_gate_rejected']is True
    assert cpp['finished']is True and cpp['complete']is True and [r['probe']['checks_passed']for r in cpp['probes']]==[39,64]and cpp['models_created']==0
    assert cpp['probes'][0]['probe']['actual_source_batches_checked']==270 and cpp['probes'][1]['probe']['schema2_batches_checked']==540
    assert source_closure(SDK)==before and base_records=={p.relative_to(base).as_posix():record(p)for p in base.rglob('*')if p.is_file()}
    state.update(complete=True,Python_tests_passed=242,schema1_CPP_checks=39,schema2_CPP_checks=64,schema1_batches_checked=270,schema2_batches_checked=540,
        actual_retained_parents=10,actual_unclosed_main_P6_negative_gate_passed=True,compiled_source_unchanged=True,original_source_projection_unchanged=True,
        producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],
        actual_full_translation_unit_compiled=False,P7_full_runtime_and_one_plus_ten_accepted=False,
        results={key:dict(path=str(path),**record(path))for key,path in [('tests',tests_path),('cpp',cpp_path)]})
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
