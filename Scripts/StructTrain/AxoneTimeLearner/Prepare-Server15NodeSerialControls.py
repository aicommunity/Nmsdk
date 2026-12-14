"""Test committed peer-control code and issue exactly two central assignments."""
from __future__ import annotations
import argparse
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import unittest
import uuid
import xml.etree.ElementTree as ET

GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def write(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
    with Path(path).open('xb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-cache','output','data-root'):p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--producer-root',required=True);p.add_argument('--precalculation-recovery',action='store_true')
    a=p.parse_args();sys.dont_write_bytecode=True
    need(a.precalculation_recovery,'node_control_explicit_precalculation_recovery_required')
    need(socket.gethostname().upper()=='AQUA3060' and os.name=='nt','node_control_publisher_server15')
    cache=a.source_cache.resolve(strict=True);out=a.output.resolve();need(not out.exists(),'node_control_fresh_publisher');out.mkdir()
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    def git(repo,*args):return subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args])
    git(cache,'merge-base','--is-ancestor',a.producer_root,'origin/work/axone_timelearner/187-node-archive-mapping')
    source=out/'source';source.mkdir();names=('Run-AxoneNodeSerialControl.py','node_serial_control.py',
        'Run-AxoneMetadataWorker.py','node_archive_drive.py','test_node_serial_control.py','Seal-Server15Attempt.py','Launch-AxoneNodeSerialControl.ps1')
    records={}
    for name in names:
        raw=git(cache,'show',a.producer_root+':'+SCRIPTS+name);path=source/name;path.write_bytes(raw)
        if name.endswith('.py'):ast.parse(raw)
        records[name]=dict(workspace_path=SCRIPTS+name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
    own_raw=git(cache,'show',a.producer_root+':'+SCRIPTS+Path(__file__).name)
    need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==own_raw,'node_control_publisher_matches_commit')
    sys.path.insert(0,str(source));tests=module(source/'test_node_serial_control.py','node_serial_tests')
    suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
    with (out/'tests.log').open('x')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    test_report=dict(kind='axone_node_serial_control_source_tests',complete=result.wasSuccessful(),tests_run=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False,
        producer_root_commit=a.producer_root,source_records=list(records.values()))
    write(out/'tests.json',test_report);need(result.wasSuccessful() and result.testsRun==14 and not result.skipped,'node_control_source_tests_failed')
    import node_serial_control as control
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214');sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,digest_json
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    seal=module(source/'Seal-Server15Attempt.py','node_control_publisher_seal');data,marker,_=seal.root_identity(a.data_root,ARCHIVE)
    metadata_contract=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\cpp-metadata-185-03\contract.json')
    inherited=read(metadata_contract);need(source_closure(sdk)==inherited['compiled_source_closure'],'node_control_publisher_compiled_source')
    condition_name=BASE+'P5/local-m4-v1/aligned_teacher_frozen.json';raw=(sdk/condition_name).read_bytes().replace(b'\r\n',b'\n')
    condition_record=dict(workspace_path=condition_name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
    condition=json.loads(raw);need(condition['role']=='prealigned_frozen_control' and condition['plasticity_enabled'] is False,
        'node_control_publisher_frozen_control')
    cpp=(sdk/'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp').read_bytes().replace(b'\r\n',b'\n')
    trees={name:git(sdk/name,'rev-parse','HEAD^{tree}').decode().strip()for name in ('Libraries/Nmsdk-PulseLib','Rdk')}
    admissions={};negatives={}
    for node,tag in control.NODES.items():
        pointer=data/'Seals'/('main-evaluation-admission-full-2afbe214-'+tag+'-03')/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=pointer,maximum_bytes=2**30,maximum_files=2000))
        proof=read(pointer);need(proof['status']['native_checks_passed'] is True and proof['status']['execution_node']==node,
            'node_control_publisher_actual_metadata_admission');admissions[node]=pointer
        negative=data/'Seals'/('node-control-2afbe214-'+tag+'-01')/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=negative,maximum_bytes=4*1024**3,maximum_files=20000))
        previous=read(negative);folder=data/previous['attempt_relative'];process=read(folder/'native-gate/process/result.json')
        payload=folder/'native-gate/native/AxoneLocalM4/aligned_teacher_frozen';study=read(payload/'study.json')
        failures=list(ET.parse(folder/'native-gate/native.xml').iter('failure'))
        need(previous['status']['native_checks_passed'] is False and process['all_processes_closed'] is True and
            study['complete'] is False and study['failure']=='canonical_input_missing' and len(study['artifacts'])==1 and
            study['artifacts'][0]['path']=='condition.json' and {v.name for v in payload.iterdir()}=={'study.json','condition.json'} and
            len(failures)==1 and 'canonical_input_missing' in ET.tostring(failures[0],encoding='unicode'),
            'node_control_only_proven_preconstruction_failure_can_recover')
        negatives[node]=negative
    need(shutil.disk_usage(data).free>=control.LIMITS['minimum_free_bytes']+2*control.LIMITS['reserved_bytes'],
        'node_control_publisher_free_disk')
    exchange=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\node-serial-control-187-02');exchange.mkdir()
    pool=DiskCapacity(Path(r'C:\Projects\nmsdk-axone-control\node-serial-control-primary-capacity-v1'))
    with pool.transaction()as db:
        rows=db.execute("SELECT attempt_id,state FROM allocations").fetchall()
        need({row['attempt_id']:row['state']for row in rows}==
            {'node-control-2afbe214-'+tag+'-01':'committed'for tag in control.NODES.values()},'node_control_original_capacity_not_closed')
    requests=[dict(attempt_id='node-control-2afbe214-'+tag+'-02',case_id='node_serial_m4_'+tag,root_commit=a.producer_root,
        amount=control.LIMITS['reserved_bytes'],owner_nonce=str(uuid.uuid4()),purpose='native')for tag in control.NODES.values()]
    tickets=pool.reserve_many(requests);generated=[]
    claim_directory=data/'Claims/NodeSerialControl';claim_directory.mkdir(parents=True,exist_ok=True)
    for node,tag in control.NODES.items():
        attempt='node-control-2afbe214-'+tag+'-02';case='node_serial_m4_'+tag
        identity=dict(execution_node=node,execution_profile=control.PROFILE,cpp_sha256=hashlib.sha256(cpp).hexdigest(),
            production_library_trees=trees,condition_record=condition_record)
        primary=claim_directory/(digest_json(identity)+'.json')
        def ref(path):return dict(archive_relative=path.relative_to(data).as_posix(),**record(path))
        original=read(primary);need(original['identity']==identity and original['case_id']==case and
            original['attempt_id']=='node-control-2afbe214-'+tag+'-01' and
            original['producer_root_commit']=='bd09f593b3f9b177fe7315581e4816224a3c9d58','node_control_preserve_original_primary_claim')
        recovery_path=primary.with_suffix('.recovery-02.json')
        write(recovery_path,dict(kind='axone_node_control_precalculation_recovery_admission',schema_version=1,execution_node=node,
            attempt_id=attempt,producer_root_commit=a.producer_root,model_calculate_called=False,primary_claim=ref(primary),
            negative_pointer=ref(negatives[node]),compiled_cpp_sha256=hashlib.sha256(cpp).hexdigest(),
            reason='canonical_input_missing_in_ConstructCold_before_receiver_PrepareModelArchive_and_before_Calculate',
            original_primary_claim_released=False))
        recovery=dict(original_attempt_id=original['attempt_id'],original_primary_producer_root_commit=original['producer_root_commit'],
            model_calculate_called=False,negative_pointer=ref(negatives[node]),admission=ref(recovery_path))
        contract=dict(kind='axone_windows_node_serial_control_contract',schema_version=1,contract_revision=2,execution_node=node,
            compiled_root_commit=control.ROOT,execution_profile=control.PROFILE,expected_test_ids=[control.TEST],
            models_executed_by_tests=True,scientific_matrix_executed=False,maximum_parallel_workers=1,
            execution_limits=control.LIMITS,attempt_id=attempt,case_id=case,condition_record=condition_record,
            baseline_manifest_sha256='688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9',
            producer_root_commit=a.producer_root,producer_records=[records[n]for n in
                ('Run-AxoneNodeSerialControl.py','node_serial_control.py','Run-AxoneMetadataWorker.py','node_archive_drive.py')],
            primary_claim=ref(primary),capacity_ticket=ref(tickets[attempt]),metadata_pointer=ref(admissions[node]),
            metadata_contract_sha256=record(metadata_contract)['sha256'],publisher_record=record(Path(__file__)),precalculation_recovery=recovery)
        control.validate(contract,node);write(exchange/(tag+'.json'),contract)
        name=BASE+'execution/node-serial-control-v2/'+tag+'.json';path=out/'generated'/name
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((exchange/(tag+'.json')).read_bytes())
        generated.append(dict(workspace_path=name,**record(path)))
    summary=dict(kind='axone_windows_node_serial_control_preparation',complete=True,producer_root_commit=a.producer_root,
        compiled_root_commit=control.ROOT,tests=test_report,generated=generated,models_executed=False,
        new_primary_claims=0,original_primary_claims_retained=2,capacity_reserved_bytes=2*control.LIMITS['reserved_bytes'])
    write(out/'result.json',summary);print(json.dumps({k:v for k,v in summary.items()if k!='tests'}))


if __name__=='__main__':main()
