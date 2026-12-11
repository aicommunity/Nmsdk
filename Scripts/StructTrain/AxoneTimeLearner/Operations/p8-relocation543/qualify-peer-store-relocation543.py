"""Qualify explicit C14->E15 store relocation using retained control537.

No Native, models, claims or new scientific outcomes. The actual original
report, sealed primary and frozen SDK are byte-verified before and after.
"""
import ast
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-relocation543-source-01'
OUT=D/'Reviews/p8-store-relocation543-qualification-01'
JOB=C/'p8-relocation543-job-01'
PRIMARY=D/'NativeChecks/p8-peer-numeric537-n14-span25-r01-01'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_relocation543_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_relocation543_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_relocation543_source' and len(own['files'])==4,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_store_relocation543_qualification',schema_version=1,node='AQUA3060',
        actual_reference_attempt='p8-peer-numeric537-n14-span25-r01-01',actual_store_windows=1,
        actual_checks=6,original_report_rewriting_allowed=False,SDK_mutation_allowed=False,
        Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,
        TrainCal541_semantics_attested=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    sys.path.insert(0,str(SDK));return own,p


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,original_report_rewritten=False,TrainCal541_semantics_attested=False,full_P8_accepted=False)
    try:
        own,p=declaration();accepted=D/'Reviews/p8-peer-numerical539-reading-01'
        need(record(accepted/'verification.json')==dict(bytes=1201,sha256='309c38fc9a33aa8683fc91db7a8d40ca6fb3e0de09f5c2d7e239bc54e6a5c52e') and
            read(accepted/'verification.json')['complete'] is True and natural(read(accepted/'owner.json')),'accepted_actual_reference539')
        entry=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
        need(entry.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_context')
        prefix=load('P8_relocation543_qualified526',entry);module=prefix.reader_context()
        sys.path.insert(0,str(OWN));relocation=load('p8_peer_store_relocation',OWN/'p8_peer_store_relocation.py')
        parent=load('P8_relocation543_parent_reader',OWN/'p8_scientific_parent_reading.py')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import files
        before_closure=source_closure(SDK)
        sealer_path=C/'p8-reading539-source-01/Seal-Server15Attempt.py'
        need(sealer_path.read_bytes()==blob('bf9a1ce77a9e3cd7ce1efb17d71417d1d3967df0',
            'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'),'qualified539_sealer')
        sealer=load('P8_relocation543_sealer539',sealer_path)
        arguments=dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=GIB,maximum_files=10000,
            verify_pointer=D/'Seals/p8-peer-numeric537-n14-span25-r01-01/pointer.archive.json')
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments))
        root=PRIMARY/'native-gate/native/P8PeerNumericalControl';store=PRIMARY/'native-gate/native/P8PeerNumericalControlStore'
        study=module.Study(root);report=study.json('observation-store.json');window=study.json('IndependentTest_0.json')
        report_path=root/study.named('observation-store.json')['path'];before_report=record(report_path);before_store=files(store)
        origin=str(Path(read(PRIMARY/'peer-transport538.json')['origin'])/'native-gate/native/P8PeerNumericalControlStore')
        expected={window['window_reference']:('IndependentTest',0)}
        positive=relocation.audit_relocated_store(store,report,expected,original_root=origin);faults=[]
        cases=[('wrong_original_root',report,expected,origin+'-foreign'),
            ('wrong_report_root',dict(report,root=origin+'-foreign'),expected,origin),
            ('wrong_window_phase',report,{window['window_reference']:('Confirmation',0)},origin),
            ('wrong_byte_accounting',dict(report,written_bytes=report['written_bytes']+1),expected,origin)]
        for label,changed,order,original in cases:
            try:relocation.audit_relocated_store(store,changed,order,original_root=original)
            except ValueError as error:faults.append(dict(field=label,rejected=True,reason=str(error)))
            else:raise ValueError('P8_relocation543_bad_declared_metadata_accepted_'+label)
        try:parent.store_report(store,report,expected)
        except ValueError as error:faults.append(dict(field='legacy_guard_remains_strict',rejected=True,reason=str(error)))
        else:raise ValueError('P8_relocation543_legacy_root_guard_silently_weakened')
        need(len(faults)+1==p['actual_checks'] and positive['complete'] is True and positive['explicit_relocation'] is True and
            positive['original_report_rewritten'] is False,'all_six_actual_checks')
        need(record(report_path)==before_report and files(store)==before_store and source_closure(SDK)==before_closure,
            'actual_report_entire_store_and_frozen_SDK_unchanged')
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments))
        save(OUT/'relocation-checks.json',dict(complete=True,positive=positive,negative_controls=faults,actual_checks=6,
            actual_original_report=ref(report_path),actual_sealed_store_files=len(before_store),
            actual_sealed_store_bytes=sum(row['bytes'] for row in before_store.values()),
            original_report_and_all_store_files_unchanged=True,SDK_unchanged=True,
            full_managed_parent_reader_integration_requires_closed541=True,models_executed=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_checks=6,
            actual_closed_store_windows=1,explicit_store_relocation_qualified=True,legacy_default_root_guard_unchanged=True,
            checks=ref(OUT/'relocation-checks.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_reference_store_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_relocation543_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
