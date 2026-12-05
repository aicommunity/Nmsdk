"""Check retained post-Cal graph archives after all ten partial sample audits."""
import argparse,contextlib,copy,hashlib,importlib.util,io,json,socket,sys,time,traceback
from pathlib import Path
from types import SimpleNamespace
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
out=CTL/'retained-postcal-models-225-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_retained_p6_post_cal_models_audit',finished=False,complete=False,models_executed=False,
    native_cold_import_verified=False,original_unknown_runtime_preserved=True,dynamic_checkpoint=False,cases=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    deadline=time.monotonic()+8*3600
    while True:
        owner=read(CTL/'remaining-main-partial-225-owner-01/result.json')
        if owner['finished']:break
        assert time.monotonic()<deadline,'ten_numeric_audits_wait_limit';time.sleep(5)
    assert owner['complete'] and owner['conditions']==10 and owner['actual_windows']==2283
    from Scripts.StructTrain.AxoneTimeLearner import main_training_audit as graphs
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    codec=load('postcal_codec',SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py')
    payloads=load('postcal_payloads',CTL/'partial-p6-source225/Read-Server15MainP6FirstGroupFailure.py')
    seal=load('postcal_sealer',CTL/'partial-p6-source225/Seal-Server15Attempt.py')
    def verify(pointer):
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,
            archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=64*1024**3,maximum_files=1000000))
    mutation=0
    for i in range(10):
        name=f'retained-main-p6-225-{i:03d}-01';pointer=DATA/'Seals'/name/'pointer.archive.json';verify(pointer)
        audit_path=DATA/'Experiments'/name/'result.json';audit=read(audit_path)
        assert audit['analysis_complete'] and audit['numeric_identity_audit_complete'] and not audit['native_execution_verified']
        original_pointer=DATA/'Seals'/audit['attempt_id']/'pointer.archive.json';verify(original_pointer)
        folder=DATA/'NativeChecks'/audit['attempt_id']/'native-gate/native/AxoneMainEvaluation'/audit['case_id']
        def raw(name):
            candidates=[p for p in (folder/name,folder/(name+'.zlib')) if p.exists()];assert len(candidates)==1
            return payloads.payload(candidates[0])
        packet=next(r for r in audit['derived_window_ledger'] if r['id']=='test0')
        physical=json.loads(codec.payload(folder,packet['physical']));archive=json.loads(raw('evaluation-archive.json'))
        corpus=json.loads(raw('corpus.json'));lock=json.loads(raw('pre-test-lock.json'))
        assert archive['physical_identity']==physical['identity']==lock['identity']
        graph=dict(final_identity=physical['identity'],final_tree=physical['tree_model_identity'],final_receiver=physical['receiver_model_identity'])
        case=dict(source_isi_s=corpus['target']['isi_s']);check=graphs.audit_archive(archive,raw('source-training.json'),graph,case,canonical)
        if not mutation:
            changed=copy.deepcopy(archive);changed['dynamic_checkpoint']=True
            try:graphs.audit_archive(changed,raw('source-training.json'),graph,case,canonical)
            except RuntimeError:mutation+=1
            else:raise RuntimeError('dynamic_checkpoint_promotion_accepted')
        state['cases'].append(dict(case_id=audit['case_id'],archive_raw_sha256=hashlib.sha256(raw('evaluation-archive.json')).hexdigest(),
            physical_identity_sha256=canonical(physical['identity']),archive_checks=check,partial_analysis=record(audit_path),
            native_pointer=record(original_pointer),partial_pointer=record(pointer),missing_windows=len(audit['missing_windows'])))
        save();verify(original_pointer);verify(pointer)
    assert mutation==1 and len(state['cases'])==10
    state.update(complete=True,conditions=10,mutation_checks_passed=mutation,
        scope='Full archive schema, graph nodes, classes, source and bindings equal retained post-Cal physical snapshots; native import still required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
