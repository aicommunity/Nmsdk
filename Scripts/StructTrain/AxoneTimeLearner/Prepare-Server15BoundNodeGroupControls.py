"""Issue twenty finite peer controls after real serial parity and fresh resources."""
from __future__ import annotations
import argparse
import ast
import contextlib
from datetime import datetime,timezone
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

GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def encoded(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
def write(path,value):
    with Path(path).open('xb')as stream:stream.write(encoded(value));stream.flush();os.fsync(stream.fileno())
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-cache','output','data-root'):p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--capacity-observations',type=Path);p.add_argument('--source-tests-only',action='store_true')
    p.add_argument('--producer-root',required=True);a=p.parse_args();sys.dont_write_bytecode=True
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','node_group_publisher_server15')
    cache=a.source_cache.resolve(strict=True);out=a.output.resolve();need(not out.exists(),'node_group_fresh_publication');out.mkdir()
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    def git(repo,*args):return subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args])
    git(cache,'merge-base','--is-ancestor',a.producer_root,'origin/work/axone_timelearner/220-bound-parallel-control')
    source=out/'source';source.mkdir()
    # This list is fixed independently of the unexecuted helper module.
    names=('Run-AxoneBoundNodeGroupControl.py','Run-AxoneBoundNodeGroupSlot.py','bound_node_group_control.py','node_group_control.py','node_archive_drive.py',
        'windows_group_coordinator.py','windows_group_reservation.py','windows_owned_worker.py','Run-AxoneMetadataWorker.py',
        'Launch-AxoneBoundNodeGroupControl.ps1','test_bound_node_group_control.py','Seal-Server15Attempt.py','Finalize-Server15BoundNodeGroupControls.py')
    records={}
    for name in names:
        raw=git(cache,'show',a.producer_root+':'+SCRIPTS+name);(source/name).write_bytes(raw)
        if name.endswith('.py'):ast.parse(raw)
        records[name]=dict(workspace_path=SCRIPTS+name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
    need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==git(cache,'show',a.producer_root+':'+SCRIPTS+Path(__file__).name),
        'node_group_publisher_committed_source')
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0');sys.path[:0]=[str(source),str(sdk)]
    import bound_node_group_control as c
    tests=module(source/'test_bound_node_group_control.py','node_group_source_tests');suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
    with (out/'tests.log').open('x')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    report=dict(kind='axone_node_group_source_tests',complete=result.wasSuccessful(),tests_run=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False,producer_root_commit=a.producer_root)
    write(out/'tests.json',report);need(result.wasSuccessful() and result.testsRun==17 and not result.skipped,'node_group_source_tests_failed')
    if a.source_tests_only:
        write(out/'result.json',dict(kind='axone_node_group_source_preparation',complete=True,tests=report,models_executed=False))
        print(json.dumps(report));return
    need(a.capacity_observations is not None,'node_group_actual_capacity_observations_required')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,digest_json
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    seal=module(source/'Seal-Server15Attempt.py','node_group_publisher_sealer');data,marker,_=seal.root_identity(a.data_root,ARCHIVE)
    transport_path=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\0af2f8e0-01\transport.json');transport=read(transport_path)
    need(source_closure(sdk)==transport['compiled_source_closure'] and transport['compiled_root_commit']==c.ROOT,
        'node_group_publisher_exact_compiled_sdk')
    observations=a.capacity_observations.resolve(strict=True)
    need(observations.parent==Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control') and
        observations.name.startswith('bound-node-group-220-capacity-'),'node_group_capacity_observation_scope')
    producers=[records[n]for n in c.PRODUCERS];proofs={};capacity_records={}
    def verify(path,role):
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=path,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(path);need(pointer['status']['role']==role,'node_group_admission_role');return pointer,data/pointer['attempt_relative']
    for node,tag in c.NODES.items():
        probe=read(observations/(tag+'.json'));age=(datetime.now(timezone.utc)-datetime.fromisoformat(probe['created_utc'])).total_seconds()
        need(probe['kind']=='axone_node_group_capacity_observation' and probe['execution_node']==node and
            probe['producer_records']==producers and probe['execution_limits']==c.LIMITS and
            len(probe['samples'])==2 and all(c.enough(s)for s in probe['samples']) and -60<=age<=300 and
            probe['local_free_bytes']>=c.LIMITS['minimum_local_free_bytes']+2*c.GIB,'node_group_fresh_actual_node_capacity')
        git(cache,'merge-base','--is-ancestor',probe['producer_root_commit'],a.producer_root)
        capacity_records[node]=dict(path=str(observations/(tag+'.json')),**record(observations/(tag+'.json')))
        native=data/'Seals'/('bound-control-0af2f8e0-'+tag+'-01')/'pointer.archive.json'
        analysis=data/'Seals'/('bound-control-0af2f8e0-'+tag+'-01-analysis-01')/'pointer.archive.json'
        np,nf=verify(native,'native');ap,af=verify(analysis,'analysis');ar=read(af/'result.json');nr=read(nf/'result.json')
        need(np['status']['native_checks_passed']is True and nr['execution_node']==node and nr['compiled_root_commit']==c.ROOT and
            ar['analysis_complete']is True and ar['windows']==9 and ar['samples_per_window']==30001 and
            ar['native_manifest_sha256']==np['manifest']['sha256'] and
            all(pair[key]['bytewise_equal']is True for pair in ar['trace_pairs']for key in ('trace','feedback_trace')),
            'node_group_real_single_control_parity_required')
        proofs[node]=(native,analysis)
    need(shutil.disk_usage(data).free>=c.LIMITS['minimum_archive_free_bytes']+20*c.LIMITS['reserved_primary_bytes']+
        2*c.LIMITS['group_metadata_bytes'],'node_group_aggregate_archive_capacity')
    exchange=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\bound-node-group-220-01');exchange.mkdir()
    pool=DiskCapacity(Path(r'C:\Projects\nmsdk-axone-control\bound-runtime-control-primary-capacity-v1'))
    with pool.transaction()as db:
        allocations=db.execute('SELECT attempt_id,state FROM allocations').fetchall()
        need(len(allocations)==6 and all(row['state']=='committed'for row in allocations),'bound_group_serial_accounting_not_complete')
        quantities=pool.quantities(db)
        required=20*c.LIMITS['reserved_primary_bytes']+2*c.LIMITS['group_metadata_bytes']
        need(quantities['committed_bytes']+quantities['reserved_bytes']+required<=quantities['capacity_bytes'],
            'bound_group_actual_registry_capacity')
    requests=[dict(attempt_id=c.label(tag,i),case_id='node_group_'+tag+'_p'+str(i).zfill(2),root_commit=a.producer_root,
        amount=c.LIMITS['reserved_primary_bytes'],owner_nonce=str(uuid.uuid4()),purpose='native')for tag in c.NODES.values()for i in range(10)]
    requests.extend(dict(attempt_id=c.group_label(tag),case_id='node_group_'+tag+'_metadata',root_commit=a.producer_root,
        amount=c.LIMITS['group_metadata_bytes'],owner_nonce=str(uuid.uuid4()),purpose='analysis')for tag in c.NODES.values())
    tickets=pool.reserve_many(requests);generated=[];claim_directory=data/'Claims/BoundNodeGroupControl';claim_directory.mkdir(parents=True,exist_ok=True)
    condition_name=c.BASE+'P5/local-m4-v1/aligned_teacher_frozen.json';raw=(sdk/condition_name).read_bytes().replace(b'\r\n',b'\n')
    condition_record=dict(workspace_path=condition_name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
    cpp=(sdk/'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp').read_bytes().replace(b'\r\n',b'\n')
    trees={name:git(sdk/name,'rev-parse','HEAD^{tree}').decode().strip()for name in ('Libraries/Nmsdk-PulseLib','Rdk')}
    def reference(path):return dict(archive_relative=path.relative_to(data).as_posix(),**record(path))
    def publish(name,document,target):
        raw=encoded(document);need(len(raw)<=1024**2,'node_group_configuration_size')
        path=out/'generated'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);target.write_bytes(raw)
        r=dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest());generated.append(r);return r
    for node,tag in c.NODES.items():
        directory=exchange/tag;directory.mkdir();native,analysis=proofs[node];slots=[]
        serial=read(data/read(native)['attempt_relative']/'runtime.json')
        context=dict(kind='axone_bound_runtime_group_context',compiled_root_commit=c.ROOT,runtime_fingerprint=c.FINGERPRINT,
            serial_native_pointer=reference(native),serial_analysis_pointer=reference(analysis),
            compiled_source_closure=serial['source_closure'],build_flags=serial['build_flags'],
            protocol_sha256=record(sdk/(BASE+'protocols/P6-main-bound-admission-v1.json'))['sha256'],
            runtime_transport_sha256=record(transport_path)['sha256'],compiler_transport_sha256=transport['compiler_transport_sha256'])
        inherited_path=directory/'runtime-context.json'
        publish(BASE+'execution/bound-node-group-control-v1/'+tag+'/runtime-context.json',context,inherited_path)
        for i in range(10):
            case='p'+str(i).zfill(2);attempt=c.label(tag,i)
            identity=dict(execution_node=node,execution_profile=c.PROFILE,parallel_index=i,condition_record=condition_record,
                cpp_sha256=hashlib.sha256(cpp).hexdigest(),production_library_trees=trees,serial_native_manifest=read(native)['manifest'],
                runtime_fingerprint=c.FINGERPRINT)
            primary=claim_directory/(digest_json(identity)+'.json');write(primary,dict(kind='axone_bound_runtime_group_primary_claim',
                schema_version=1,execution_node=node,case_id=case,attempt_id=attempt,execution_profile=c.PROFILE,identity=identity,
                producer_root_commit=a.producer_root,compiled_root_commit=c.ROOT,expires=False,automatic_retry_allowed=False))
            config=dict(kind='axone_bound_runtime_group_slot_contract',schema_version=1,execution_node=node,case_id=case,attempt_id=attempt,
                compiled_root_commit=c.ROOT,producer_root_commit=a.producer_root,execution_profile=c.PROFILE,
                primary_claim=reference(primary),capacity_ticket=reference(tickets[attempt]))
            r=publish(BASE+'execution/bound-node-group-control-v1/'+tag+'/'+case+'.json',config,directory/(case+'.json'))
            slots.append(dict(case_id=case,attempt_id=attempt,configuration=r))
        group=dict(kind='axone_bound_runtime_node_group_contract',schema_version=1,execution_node=node,compiled_root_commit=c.ROOT,
            producer_root_commit=a.producer_root,execution_profile=c.PROFILE,models_requested=True,scientific_matrix_executed=False,
            plasticity_enabled=False,runtime_fingerprint=c.FINGERPRINT,
            expected_test_id=c.TEST,execution_limits=c.LIMITS,producer_records=producers,slots=slots,condition_record=condition_record,
            serial_native_pointer=reference(native),serial_analysis_pointer=reference(analysis),
            runtime_context_record=record(inherited_path),capacity_observation=capacity_records[node],
            metadata_capacity_ticket=reference(tickets[c.group_label(tag)]))
        c.validate_group(group,node);publish(BASE+'execution/bound-node-group-control-v1/'+tag+'/group.json',group,directory/'group.json')
    summary=dict(kind='axone_node_group_control_preparation',complete=True,producer_root_commit=a.producer_root,
        compiled_root_commit=c.ROOT,source_tests=report,generated=generated,primary_claims=20,
        reserved_primary_bytes=20*c.LIMITS['reserved_primary_bytes'],models_executed=False)
    write(out/'result.json',summary);print(json.dumps({k:v for k,v in summary.items()if k not in ('generated','source_tests')}))


if __name__=='__main__':main()
