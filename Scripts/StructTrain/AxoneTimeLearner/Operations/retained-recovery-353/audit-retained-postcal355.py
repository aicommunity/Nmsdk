"""Qualify, then audit all ten retained g06 post-Cal graphs without model runs."""
import ast
import contextlib
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'retained-postcal355-source-01'
OWNER = C / 'retained-postcal355-owner-01'
OUT = D / 'Reviews/retained-postcal355-01'
ROOT = 'b80d969ba8fdd93227673bb6a48047aa28b70c42'
ARCHIVE = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),
                  GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
sys.path[:0] = [str(OWN), str(SDK), str(SDK/SCRIPTS)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 4*1024**2, 'bounded_metadata_size'
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def reference(path):
    return dict(path=str(path), **record(path))


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2, 'bounded_output_document'
    temporary = Path(str(path)+'.new')
    with temporary.open('xb') as stream: stream.write(raw)
    os.replace(temporary,path)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid'
            and job['returncode']==0 and job['all_processes_closed']
            and not job['descendants_terminated'])


def available_memory():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong) for s in
            ('total_physical','available_physical','total_page','available_page',
             'total_virtual','available_virtual','available_extended')]
    value=Memory();value.length=ctypes.sizeof(value)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(value)):raise ctypes.WinError(ctypes.get_last_error())
    return int(value.available_physical)


def git(repo, *args):
    return subprocess.check_output([str(GIT),'--no-optional-locks','-c','gc.auto=0',
        '-c','maintenance.auto=false','-C',str(repo),*args], creationflags=0x08000000)


def dependencies(own):
    for row in own['dependencies'].values():
        assert record(row['path']) == {k:row[k] for k in ('bytes','sha256')}


def publication(import_packs=False):
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    if import_packs:
        for row in own['packs']:
            path=OWN/row['name']; assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as stream:
                result=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),
                    'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert result.returncode==0, result.stderr.decode(errors='replace')
    assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    for row in own['files']:
        path=OWN/row['name']; assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=row['workspace_path'])
    assert Path(__file__).read_bytes()==git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    policy=read(OWN/'protocol.json')
    assert json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+own['protocol_path']))==policy
    assert policy['kind']=='axone_retained_postcal_documents_audit_protocol'
    assert policy['runtime_execution_allowed'] is False and policy['p7_native_authorized'] is False
    assert policy['expected_source_tests']==18 and policy['compiled_root_commit']==ROOT
    assert policy['maximum_memory_bytes']==2*1024**3 and policy['maximum_processes']==16
    assert policy['maximum_wall_seconds']==28800 and policy['maximum_output_bytes']==64*1024**2
    assert [r['ordinal'] for r in policy['cases']]==list(range(60,70))
    assert len({r['case_id'] for r in policy['cases']})==10
    dependencies(own)
    return own,policy


def verify(seal, pointer):
    with contextlib.redirect_stdout(io.StringIO()):
        seal.verify(SimpleNamespace(data_root=D,archive_id=ARCHIVE,verify_pointer=Path(pointer),
            maximum_bytes=64*1024**3,maximum_files=1000000))


def reader_owner(row):
    item=row['reader_owner']; assert record(item['path'])=={k:item[k] for k in ('bytes','sha256')}
    owner=read(item['path']); assert owner['finished'] and owner['complete']
    if row['ordinal']==60:
        assert natural(owner['owned_job']) and owner['verification']['complete']
        checked=owner['verification']; assert natural(checked['original_numeric_owned_job'])
        assert checked['pointer']==row['analysis_pointer']
        assert checked['original_numeric_result_record']==row['analysis_result']
    else:
        assert owner['models_executed'] is False and owner['Native_repeated'] is False
        checked=next(r for r in owner['readings'] if r['ordinal']==row['ordinal'])
        assert natural(checked['owned_job']) and checked['analysis_complete']
        assert checked['pointer']==row['analysis_pointer']


def audit_case(own, row, before):
    dependencies(own); reader_owner(row)
    h=load('postcal352_lineage',SDK/SCRIPTS/'main_evaluation_lineage.py')
    codec=load('postcal352_codec',own['dependencies']['codec']['path'])
    graphs=load('postcal352_graphs',SDK/SCRIPTS/'main_training_audit.py')
    seal=load('postcal352_native_seal',own['dependencies']['seal']['path'])
    analysis_seal=load('postcal352_analysis_seal_'+str(row['ordinal']),row['analysis_adapter']['path'])
    assert record(row['analysis_adapter']['path'])=={k:row['analysis_adapter'][k] for k in ('bytes','sha256')}
    seal.root_identity(D,ARCHIVE)
    ordinal=row['ordinal']; case=row['case_id']; attempt=f'peer-main-b80d969b-{ordinal:03d}-01'
    pointer=D/'Seals'/attempt/'pointer.archive.json'; gate=D/'NativeChecks'/attempt
    verify(seal,pointer); analysis_pointer=Path(row['analysis_pointer']['path'])
    assert record(analysis_pointer)=={k:row['analysis_pointer'][k] for k in ('bytes','sha256')}
    verify(analysis_seal,analysis_pointer)
    result_path=Path(row['analysis_result']['path'])
    assert record(result_path)=={k:row['analysis_result'][k] for k in ('bytes','sha256')}
    partial=read(result_path); original=read(gate/'result.json'); job=read(gate/'native-gate/process/result.json')
    assert partial['native_pointer']==reference(pointer)
    assert original['native_checks_passed'] is False and original['compiled_root_commit']==ROOT
    assert original['selected_test_id']=='P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+case
    assert job['all_processes_closed'] and not job['descendants_terminated']
    assert job['execution']=='process_error' and job['returncode']==1
    assert read(gate/'runtime.json')['source_closure']==before
    from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as packed
    bundle=gate/'peer-inputs.bundle.json'; verification=packed.verify(bundle,verify_originals=True)
    assert read(gate/'input-bundle-before.json')==read(gate/'input-bundle-after.json')==dict(verification,original_sources_rechecked=True)
    assert record(bundle)==record(gate/'native-gate/native-inputs/exact_input_bundle')
    admission=read(gate/'native-group-admission-before.json')
    assert admission==read(gate/'native-group-admission-after.json') and admission['case_id']==case
    assert admission['caller_kernel_job_membership_verified'] and admission['scientific_execution_authorized']
    assert not admission['new_training_authorized'] and not admission['original_g00_retry_authorized']
    source,declared=h.checked_source(dict(gate=gate,protocol=read(gate/'source-protocol.json')))
    assert source==SDK
    selector=h.read(source/(h.BASE+'P6/main-axone-evaluation-index.json'))
    condition=h.source_document(source,declared,selector['configurations'][case])
    original_condition=h.source_document(source,declared,condition['source_condition_record'])
    corpus=h.source_document(source,declared,condition['corpus_record'])
    generator=load('postcal352_generator',source/SCRIPTS/'generate_main_axone_evaluation_source.py')
    generator.validate(condition,original_condition,corpus)
    binder=load('postcal352_binder',source/SCRIPTS/'bind_main_axone_evaluation.py')
    parent=binder.bound_parent(source,D,case,condition['training_binding'],seal)
    folder=gate/'native-gate/native/AxoneMainEvaluation'/case; study=read(folder/'study.json'); records=study['artifacts']
    assert len({r['path'] for r in records})==len(records)
    assert {p.name for p in folder.iterdir()}=={'study.json',*(r['path'] for r in records)}
    helper=load('postcal352_documents',OWN/'retained_postcal_parent.py')
    def raw(name):return codec.payload(folder,helper.artifact(records,name))
    def document(name):return json.loads(raw(name))
    assert document('condition.json')==condition and read(gate/'main-condition.json')==condition
    assert document('input-condition.json')==original_condition and document('corpus.json')==corpus
    assert document('training-inputs.json')==condition['training_binding']
    assert raw('source-archive.json')==parent['archive_raw'] and raw('source-training.json')==parent['training_raw']
    assert raw('source-training-analysis.json')==(D/condition['training_binding']['training_analysis']['data_relative_path']).read_bytes()
    imported=document('imported-identity.json'); lock=document('pre-test-lock.json')
    archive=document('evaluation-archive.json'); calibration=document('calibration.json'); physical=document('test0-physical.json')
    assert imported==json.loads(parent['archive_raw'])['physical_identity']
    summary=helper.audit_documents(condition,corpus,study,imported,lock,archive,calibration,partial,physical,
        records,canonical,codec.snapshot_threshold(physical['receiver_model_identity']))
    graph=dict(final_identity=physical['identity'],final_tree=physical['tree_model_identity'],final_receiver=physical['receiver_model_identity'])
    summary['original_graph_audit']=graphs.audit_archive(archive,parent['training_raw'],graph,dict(source_isi_s=corpus['target']['isi_s']),canonical)
    summary.update(ordinal=ordinal,original_native_pointer=reference(pointer),
        existing_numeric_pointer=row['analysis_pointer'],existing_numeric_result=row['analysis_result'],
        original_native_job_record=reference(gate/'native-gate/process/result.json'),
        original_failure=study.get('failure'),
        artifacts={name:helper.artifact(records,name) for name in
            ('evaluation-archive.json','pre-test-lock.json','calibration.json','corpus.json','test0-physical.json')})
    verify(seal,pointer); verify(analysis_seal,analysis_pointer)
    assert record(result_path)=={k:row['analysis_result'][k] for k in ('bytes','sha256')}
    binder.bound_parent(source,D,case,condition['training_binding'],seal)
    dependencies(own)
    return summary


def audit():
    own,policy=publication(import_packs=True); qualified_inputs(own,policy); before=source_closure(SDK)
    assert before['root']['head']==ROOT and all(v['status']=='' for v in before.values())
    group=read(D/'Experiments/peer-main-b80d969b-g06-n15-01/result.json')
    assert group['finished'] and group['all_owned_worker_jobs_closed'] and not group['complete']
    assert group['group_ordinal']==6 and group['compiled_root_commit']==ROOT and group['execution_node']=='AQUA3060'
    state=dict(kind='axone_retained_postcal_documents_audit',schema_version=1,
        complete=False,finished=False,models_executed=False,numeric_trace_audit_repeated=False,
        p7_parent_admitted=False,full_p6_test_attested=False,full_p7_scope_parents=310,
        full_p7_scope_batches=16740,cases=[])
    save(OUT/'verification.json',state)
    for row in policy['cases']:
        try: result=audit_case(own,row,before)
        except Exception: result=dict(ordinal=row['ordinal'],case_id=row['case_id'],
            frozen_postcal_documents_verified=False,error=traceback.format_exc(),p7_parent_admitted=False)
        state['cases'].append(result); save(OUT/'verification.json',state)
    assert source_closure(SDK)==before
    publication()
    state.update(finished=True,complete=len(state['cases'])==10 and all(r['frozen_postcal_documents_verified'] for r in state['cases']),
                 compiled_sdk_unchanged=True)
    save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def qualified_inputs(own,policy):
    assert policy['schema_version']==2 and policy['source_tests_repeated'] is False
    assert policy['minimum_available_physical_bytes']==4*1024**3
    assert available_memory()>=policy['minimum_available_physical_bytes']
    assert shutil.disk_usage(D).free>=64*1024**3
    documents={}
    for key,row in policy['qualification354'].items():
        assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        documents[key]=read(row['path'])
    owner=documents['owner'];proof=documents['proof'];preflight=documents['preflight'];manifest=documents['source']
    assert owner['finished'] is True and owner['complete'] is True and natural(owner['owned_job'])
    assert proof['complete'] is True and proof['producer_root']=='90489304c578f21cacc7b48ea3be0099a8687095'
    assert proof['tests']==dict(tests_run=18,failures=0,errors=0,skipped=0)
    assert proof['actual_metadata_capsules_checked']==10 and proof['compiled_sdk_unchanged'] is True
    assert {k:owner['verification'][k] for k in ('bytes','sha256')}=={k:policy['qualification354']['proof'][k] for k in ('bytes','sha256')}
    assert preflight['complete'] is True and preflight['full_native_archive_audit'] is False
    assert [r['ordinal'] for r in preflight['cases']]==list(range(60,70))
    assert all(r['metadata_checks_passed'] is True and r['p7_parent_admitted'] is False for r in preflight['cases'])
    assert manifest['root_commit']==proof['producer_root']
    for name in ('retained_postcal_parent.py','test_retained_postcal_parent.py'):
        row=next(r for r in manifest['files'] if r['name']==name)
        assert record(OWN/name)=={k:row[k] for k in ('bytes','sha256')}
    previous={}
    for key,row in policy['previous353'].items():
        assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        previous[key]=read(row['path'])
    old=previous['owner'];job=previous['job'];reading=previous['verification']
    assert old['finished'] is True and old['complete'] is False and old['owned_job']==job
    assert job['all_processes_closed'] is True and job['descendants_terminated'] is False
    assert job['execution']=='process_error' and job['validity']=='valid' and job['returncode']==1
    assert reading['finished'] is True and reading['complete'] is False
    assert [r['ordinal'] for r in reading['cases']]==list(range(60,70))
    assert all(r['frozen_postcal_documents_verified'] is False and "KeyError: 'span_ms'" in r['error'] for r in reading['cases'])
    assert reading['models_executed'] is False and reading['numeric_trace_audit_repeated'] is False


def main():
    if sys.argv[1:]==['--audit-worker']:return audit()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_postcal355_owner',complete=False,finished=False,
        models_executed=False,numeric_trace_audit_repeated=False,p7_parent_admitted=False,
        phase='qualified_source354_full_archive_audit',pid=os.getpid(),producer_root=own['root_commit'])
    save(OWNER/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--audit-worker'],
                output=D/'Reviews/retained-postcal355-job-01',memory_bytes=2*1024**3,
                maximum_processes=16,maximum_wall_seconds=28800) as child:
            stop=None
            while True:
                total=sum(p.stat().st_size for root in (OUT,D/'Reviews/retained-postcal355-job-01')
                          for p in root.rglob('*') if p.is_file())
                if total>=64*1024**2-1024**2 or shutil.disk_usage(D).free<64*1024**3:
                    stop='metadata_output_or_disk_budget'
                job=child.cancel() if stop else child.poll()
                if job is not None:break
                time.sleep(2)
        state.update(owned_job=job,stop_reason=stop)
        proof=OUT/'verification.json'
        if proof.exists():
            state['verification']=reference(proof)
            state['complete']=natural(job) and read(proof)['complete'] is True and stop is None
        else:state['verification_missing']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
