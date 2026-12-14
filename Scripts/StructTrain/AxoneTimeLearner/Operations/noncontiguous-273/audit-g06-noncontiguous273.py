"""Read retained case062 windows around its pinned damaged CSV; never replay Native."""
import argparse,ast,contextlib,ctypes,hashlib,importlib.util,io,json,os,re,socket,subprocess,sys,traceback,uuid
from pathlib import Path
from types import SimpleNamespace
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
ROOT='b80d969ba8fdd93227673bb6a48047aa28b70c42';ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def natural(job):
    return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def check_dependencies(config):
    assert record(Path(__file__))==config['entry_record']
    for row in config['dependencies'].values():assert record(row['path'])=={k:row[k]for k in('bytes','sha256')}
def memory():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong)for s in
            ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','available_extended')]
    value=Memory();value.length=ctypes.sizeof(value);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(value)):raise ctypes.WinError(ctypes.get_last_error())
    return int(value.available_physical)

def analyze(config,ordinal,output):
    check_dependencies(config);recipe=config['recipe'];case=recipe['case_ids'][ordinal-60]
    assert 60<=ordinal<=69 and output.parent==DATA/'Experiments'and not output.exists();output.mkdir()
    state=dict(kind='axone_retained_noncontiguous_main_evaluation_analysis',schema_version=2,analysis_complete=False,
        model_executed=False,new_training=False,new_calibration=False,native_execution_verified=False,
        complete_test_attested=False,classification_attested=False,original_failure_preserved=True,
        case_id=case,ordinal=ordinal,producer_commit=config['producer_commit'],progress_windows=0,
        original_runtime_root=ROOT,new_native_execution_authorized=False,missing_samples_reconstructed=False)
    def update():save(output/'result.json',state)
    update()
    try:
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        before=source_closure(SDK);assert before['root']['head']==ROOT and all(v['status']==''for v in before.values())
        partial_path=Path(config['dependencies']['partial']['path']);raw_partial=partial_path.read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha1(b'blob '+str(len(raw_partial)).encode()+b'\0'+raw_partial).hexdigest()==recipe['noncontiguous_auditor_git_blob']
        partial=load('g06_noncontiguous_auditor',partial_path)
        codec,checker,seal=(load('g06_'+name,config['dependencies'][name]['path'])for name in('codec','checker','seal'))
        seal.root_identity(DATA,ARCHIVE)
        attempt=f'peer-main-b80d969b-{ordinal:03d}-01';pointer=DATA/'Seals'/attempt/'pointer.archive.json'
        def verify():
            with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,archive_id=ARCHIVE,
                verify_pointer=pointer,maximum_bytes=64*1024**3,maximum_files=1000000))
        verify();gate=DATA/'NativeChecks'/attempt;proof=read(pointer);job=read(gate/'native-gate/process/result.json')
        original=read(gate/'result.json');runtime=read(gate/'runtime.json')
        assert proof['attempt_relative']=='NativeChecks/'+attempt and proof['status']['role']=='native'
        assert proof['status']['native_checks_passed']is False and original['native_checks_passed']is False
        assert job['all_processes_closed']and not job['descendants_terminated']and job['execution']=='process_error'and job['returncode']==1
        assert runtime['source_closure']['root']['head']==ROOT and original['compiled_root_commit']==ROOT
        assert runtime['source_closure']==before
        assert original['selected_test_id']=='P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+case
        group=read(DATA/'Experiments/peer-main-b80d969b-g06-n15-01/result.json')
        assert group['finished']and group['all_owned_worker_jobs_closed']and not group['complete']and group['group_ordinal']==6
        assert group['execution_node']=='AQUA3060'and group['compiled_root_commit']==ROOT
        from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as packed
        bundle=gate/'peer-inputs.bundle.json';verification=packed.verify(bundle,verify_originals=True)
        assert read(gate/'input-bundle-before.json')==read(gate/'input-bundle-after.json')==dict(verification,original_sources_rechecked=True)
        assert record(bundle)==record(gate/'native-gate/native-inputs/exact_input_bundle')
        admission=read(gate/'native-group-admission-before.json')
        assert admission==read(gate/'native-group-admission-after.json')and admission['case_id']==case
        assert admission['caller_kernel_job_membership_verified']and admission['scientific_execution_authorized']
        assert not admission['new_training_authorized']and not admission['original_g00_retry_authorized']
        # These are the actual full b80 reader's source/document/parent checks.
        # The older pipeline.context also compares a historical C++ declaration
        # and is not the qualified peer runtime's analysis interface.
        h=load('g06_actual_lineage',SDK/SCRIPTS/'main_evaluation_lineage.py')
        source,declared=h.checked_source(dict(gate=gate,protocol=read(gate/'source-protocol.json')))
        assert source==SDK
        selector=h.read(source/(h.BASE+'P6/main-axone-evaluation-index.json'))
        assert selector['runtime_execution_allowed']is True and selector['kind']=='axone_main_evaluation_index'
        bound=h.source_document(source,declared,selector['configurations'][case])
        condition=h.source_document(source,declared,bound['source_condition_record'])
        corpus=h.source_document(source,declared,bound['corpus_record'])
        generator=load('g06_actual_generator',source/SCRIPTS/'generate_main_axone_evaluation_source.py')
        generator.validate(bound,condition,corpus)
        binder=load('g06_actual_parent_binder',source/SCRIPTS/'bind_main_axone_evaluation.py')
        parent=binder.bound_parent(source,DATA,case,bound['training_binding'],seal)
        context=SimpleNamespace(config=bound,condition=condition,corpus=corpus,parent=parent)
        folder=gate/'native-gate/native/AxoneMainEvaluation'/case;study=read(folder/'study.json')
        assert study['kind']=='axone_main_evaluation_observation'and study['id']==case and study['complete']is False
        records={row['path']:row for row in study['artifacts']}
        assert len(records)==len(study['artifacts'])and {p.name for p in folder.iterdir()}=={'study.json',*records}
        def member(name):
            choices=[records[n]for n in(name,name+'.zlib')if n in records];assert len(choices)==1;return choices[0]
        def raw(name):return codec.payload(folder,member(name))
        def document(name):return json.loads(raw(name))
        assert document('condition.json')==context.config and read(gate/'main-condition.json')==context.config
        assert document('input-condition.json')==context.condition and document('corpus.json')==context.corpus
        assert document('training-inputs.json')==context.config['training_binding']
        assert raw('source-archive.json')==context.parent['archive_raw']and raw('source-training.json')==context.parent['training_raw']
        assert raw('source-training-analysis.json')==(DATA/context.config['training_binding']['training_analysis']['data_relative_path']).read_bytes()
        imported=document('imported-identity.json');lock=document('pre-test-lock.json');archive=document('evaluation-archive.json')
        assert imported==json.loads(context.parent['archive_raw'])['physical_identity']and archive['physical_identity']==lock['identity']
        assert archive['dynamic_checkpoint']is False and archive['training_attested']is False
        calibration=document('calibration.json');plan=partial.window_plan(context.corpus,calibration);packets=[]
        for item in plan:
            names=[item['id']+suffix for suffix in('.csv','-observation.json','-physical.json')]
            if all(any(name in records for name in(base,base+'.zlib'))for base in names):
                packets.append(dict(id=item['id'],**{key:member(name)for key,name in zip(('trace','observation','physical'),names)}))
        lookup={row['id']:row for row in packets};indexed=study['index']
        assert len({row['id']for row in indexed})==len(indexed)
        for row in indexed:
            assert row['id']in lookup and all(row[key]==lookup[row['id']][key]for key in('trace','observation','physical'))
        def progress(done,total):
            state.update(progress_windows=done,candidate_windows=total)
            if done==1 or done%10==0 or done==total:update()
        assert ordinal==62 and len(packets)==214 and len(indexed)==214
        assert record(folder/'study.json')==recipe['original_study_record']
        audit=partial.audit(folder,packets,context.corpus,calibration,imported,lock,codec,checker,canonical,progress)
        assert audit['actual_windows']==212 and len(audit['missing_windows'])==71
        audit_kind=audit.pop('kind')
        assert audit_kind=='axone_retained_noncontiguous_window_numeric_identity_audit'
        assert audit['actual_windows']<=study['complete_sample_windows']<=study['actual_source_presentations']
        verify();check_dependencies(config);assert source_closure(SDK)==before
        state.update(attempt_id=attempt,original_runtime_root=ROOT,native_pointer=dict(path=str(pointer),**record(pointer)),
            original_process=job,original_runtime_provenance=job.get('runtime_provenance'),
            classifier_declared_in_original_lock=lock['classifier_accepted_before_test'],
            source_training_complete=context.config['training_binding']['training_complete'],
            original_failure=study.get('failure'),original_actual_source_presentations=study['actual_source_presentations'],
            original_complete_sample_windows=study['complete_sample_windows'],original_indexed_windows=len(indexed),
            original_interrupted_window_samples=study.get('interrupted_window_samples'),
            original_interrupted_window_saw_source=study.get('interrupted_window_saw_source'),
            derived_window_ledger=packets,new_native_execution_authorized=False,audit_kind=audit_kind,**audit)
        state['kind']='axone_retained_noncontiguous_main_evaluation_analysis'
        state['analysis_complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['analysis_complete']else 1

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=Path,required=True);parser.add_argument('--worker',type=int);parser.add_argument('--output',type=Path)
    args=parser.parse_args();config=read(args.config);check_dependencies(config)
    if args.worker is not None:
        assert args.output is not None
        return analyze(config,args.worker,args.output)
    assert args.output is None
    qualified=read(config['source_qualification_owner'])
    assert qualified['finished']and qualified['complete']and natural(qualified['owned_job'])
    assert qualified['qualification']['complete']and qualified['qualification']['producer_commit']==config['producer_commit']and qualified['qualification']['tests_passed']==30
    recipe=config['recipe'];ordinals=config['ordinals'];assert ordinals and len(ordinals)==len(set(ordinals))and all(type(i)is int and 60<=i<=69 for i in ordinals)
    assert recipe['kind']=='axone_g06_retained_noncontiguous_numeric_audit_protocol'and recipe['compiled_root_commit']==ROOT
    assert recipe['analysis_execution_allowed']and not recipe['runtime_execution_allowed']and not recipe['new_native_execution_allowed']
    for key,repo in(('root_pack',CACHE),('bin_pack',CACHE/'Bin')):
        pack=config[key];path=C/pack['name'];assert path.name==pack['name']and record(path)=={k:pack[k]for k in('bytes','sha256')}
        with path.open('rb')as stream:
            done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
    own=Path(__file__);assert own.read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output([str(GIT),'-C',str(CACHE),'show',config['producer_commit']+':'+config['workspace_path']],creationflags=0x08000000)
    assert json.loads(subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',config['bin_commit']+':'+config['protocol_path']],creationflags=0x08000000))==recipe
    out=C/config['owner_name'];assert not out.exists();out.mkdir();state=dict(kind='axone_g06_retained_noncontiguous_numeric_owner',complete=False,finished=False,
        models_executed=False,Native_repeated=False,ordinals=ordinals,readings=[])
    def update():save(out/'result.json',state)
    update()
    try:
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        seal=load('g06_owner_analysis_seal',config['dependencies']['analysis_seal']['path']);seal.root_identity(DATA,ARCHIVE)
        previous=read(config['failed_reader_owner']['path']);assert record(config['failed_reader_owner']['path'])=={k:config['failed_reader_owner'][k]for k in('bytes','sha256')}
        assert previous['finished']and not previous['complete']
        prior=next(r for r in previous['readings']if r['ordinal']==62);assert prior['owned_job']['all_processes_closed']and not prior['analysis_complete']
        preserved=read(config['previous_noncontiguous_owner']['path']);assert record(config['previous_noncontiguous_owner']['path'])=={k:config['previous_noncontiguous_owner'][k]for k in('bytes','sha256')}
        assert preserved['finished']and not preserved['complete']and all(row['owned_job']['all_processes_closed']and row['analysis_complete']is False for row in preserved['readings'])
        forensic=read(config['source_forensic_owner']['path']);assert record(config['source_forensic_owner']['path'])=={k:config['source_forensic_owner'][k]for k in('bytes','sha256')}
        assert forensic['finished']and forensic['complete']and natural(forensic['owned_job'])and forensic['verification']['checked_files']==214
        assert ordinals==[62]
        for ordinal in ordinals:
            assert memory()>=recipe['minimum_available_physical_bytes']
            suffix=config['attempt_suffix'];assert type(suffix)is int and 1<=suffix<=99
            case=recipe['case_ids'][ordinal-60];name=f'main-g06-noncontiguous273-{ordinal:03d}-{suffix:02d}';output=DATA/'Experiments'/name
            original=read(DATA/'NativeChecks'/f'peer-main-b80d969b-{ordinal:03d}-01/main-condition.json')
            pool=DiskCapacity(original['capacity_policy']['registry_directory'])
            ticket=pool.reserve(name,case+'_noncontiguous_reader',config['producer_commit'],recipe['maximum_output_bytes'],str(uuid.uuid4()),purpose='analysis')
            row=dict(ordinal=ordinal,case_id=case,output=str(output),ticket_path=str(ticket));state['readings'].append(row);update()
            with OwnedWorker(python=sys.executable,entry=own,arguments=['--config',str(args.config),'--worker',str(ordinal),'--output',str(output)],
                output=DATA/'Reviews'/(name+'-job'),memory_bytes=recipe['maximum_memory_bytes'],maximum_processes=8,maximum_wall_seconds=recipe['maximum_wall_seconds'])as worker:job=worker.wait()
            row['owned_job']=job;update();assert job['all_processes_closed']
            with contextlib.redirect_stdout(io.StringIO()):
                seal.seal(SimpleNamespace(data_root=DATA,archive_id=ARCHIVE,attempt=output,role='analysis',seal_id=name,maximum_bytes=recipe['maximum_output_bytes'],maximum_files=10000))
                pointer=DATA/'Seals'/name/'pointer.archive.json'
                seal.verify(SimpleNamespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=pointer,maximum_bytes=recipe['maximum_output_bytes'],maximum_files=10000))
            row['capacity_commit']=pool.commit_analysis_closed(read(ticket)['token'],read(pointer),job)
            result=read(output/'result.json');row.update(pointer=dict(path=str(pointer),**record(pointer)),analysis_complete=result['analysis_complete']);update()
            assert natural(job)and result['analysis_complete']
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
