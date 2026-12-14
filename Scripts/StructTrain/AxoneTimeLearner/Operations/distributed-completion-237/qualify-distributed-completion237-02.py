"""Qualify catalog guards against actual retained metadata; never run a model."""
import ast,contextlib,importlib.util,io,json,os,re,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'distributed-completion237-source-02';out=CTL/'distributed-completion237-source-qualification-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True
sys.path[:0]=[str(OWN),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import distributed_main_completion as c
state=dict(kind='axone_distributed_main_completion_source_qualification',finished=False,complete=False,models_executed=False,
    original_failed_metadata_qualification_preserved=str(CTL/'distributed-completion237-source-qualification-01/result.json'))
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def imported(pack,repo):
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
save()
try:
    before=source_closure(SDK);manifest=c.read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert c.record(path)=={k:r[k]for k in('bytes','sha256')}
        imported(path,Path(r'C:\Projects\nmsdk-axone-timelearner')/('Bin'if'bin'in r['name']else''))
    for r in manifest['files']:
        raw=(OWN/r['name']).read_bytes();assert c.record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')};ast.parse(raw,filename=r['name'])
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+r['name']],creationflags=0x08000000)
        assert published==raw.replace(b'\r\n',b'\n')
    protocol_raw=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',manifest['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-distributed-main-completion-source-v1.json'],creationflags=0x08000000)
    protocol=json.loads(protocol_raw);assert protocol['source_tests']==13 and protocol['models_executed']is False and protocol['runtime_execution_allowed']is False
    with OwnedWorker(python=sys.executable,entry=OWN/'test_distributed_main_completion.py',arguments=[],output=DATA/'Reviews/distributed237-thirteen-source-tests-02',
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['test_owned_job']=job;save();assert c.natural(job)
    text=(DATA/'Reviews/distributed237-thirteen-source-tests-02/stderr.log').read_text();assert re.search(r'Ran 13 tests',text)and 'OK'in text and 'skipped='not in text
    adapter_path=CTL/'qualified-science234-source-01/Seal-Server15Attempt.py';spec=importlib.util.spec_from_file_location('distributed237_real_input_adapter',adapter_path)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter);adapter.root_identity(DATA,c.ARCHIVE)
    tail_source=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf');index=c.read(tail_source/(c.BASE+'P6/retained-main-continuation-v1/index.json'));rows=[]
    for declaration in index['configurations']:
        condition=c.source_document(tail_source,declaration);partial_ref=condition['partial_analysis_result'];partial_path=c.member(DATA,partial_ref['data_relative_path'])
        assert c.record(partial_path)=={k:partial_ref[k]for k in('bytes','sha256')};partial=c.read(partial_path)
        for field,role,full in [('original_native_pointer','original_failed_native',False),('partial_analysis_pointer','analysis',True)]:
            requested=condition[field];path=c.member(DATA,requested['archive_relative']);assert c.record(path)=={k:requested[k]for k in('bytes','sha256')}
            ref=c.pointer_ref(DATA,path);proof=c.pointer(DATA,ref,adapter,role,full)
            if field=='original_native_pointer':old=proof;assert ref['sha256']==partial['native_pointer_sha256']
        c.artifact_member(DATA,old,condition['post_cal_archive']);c.artifact_member(DATA,old,condition['pre_test_lock'])
        rows.append(c.original_prefix(condition,partial))
    assert len(rows)==10 and sum(r['original_windows']for r in rows)==2283 and sum(r['missing_windows']for r in rows)==547
    state['actual_retained_prefix_metadata']=rows;save()
    negative=DATA/'Experiments/distributed237-incomplete-matrix-cli-negative-02';registry=CTL/'distributed-main-completion-capacity-v1'
    assert not negative.exists()and not registry.exists()
    with OwnedWorker(python=sys.executable,entry=OWN/'Read-Server15DistributedMainCompletion.py',
        arguments=['--producer-root',manifest['producer_source_commit'],'--output',str(negative)],output=DATA/'Reviews/distributed237-live-incomplete-cli-02',
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=120)as worker:job=worker.wait()
    state['negative_cli_owned_job']=job;save()
    assert job['execution']=='process_error'and job['validity']=='valid'and job['returncode']==1 and job['all_processes_closed']and not job['descendants_terminated']
    stderr=(DATA/'Reviews/distributed237-live-incomplete-cli-02/stderr.log').read_text();assert 'distributed_main_completion_full_main_queue_not_closed'in stderr
    assert not negative.exists()and not registry.exists()and source_closure(SDK)==before
    state.update(complete=True,tests_passed=13,producer_source_commit=manifest['producer_source_commit'],bin_commit=manifest['bin_commit'],
        actual_prefixes=10,actual_original_windows=2283,declared_missing_windows=547,actual_full_p6_catalog_accepted=False,
        incomplete_live_matrix_rejected_before_output_and_allocation=True,compiled_source_unchanged=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
