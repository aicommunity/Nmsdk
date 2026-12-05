"""Publish three single-use numerical controls of the exact admitted b80 runtime."""
import argparse,ast,contextlib,hashlib,importlib.util,io,json,os,shutil,socket,subprocess,sys,unittest,uuid
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def load(p,name):
    spec=importlib.util.spec_from_file_location(name,p);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert os.name=='nt' and socket.gethostname().upper()=='AQUA3060' and not a.output.exists()
    out=a.output.resolve();assert out.is_relative_to(CTL);out.mkdir()
    cache=Path(r'C:\Projects\nmsdk-axone-timelearner');os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
    prefix='Scripts/StructTrain/AxoneTimeLearner/';source=out/'source';source.mkdir()
    names=('Run-AxoneHostRuntimeControl.py','host_runtime_control.py','bound_runtime_control.py','node_archive_drive.py','test_host_runtime_control.py','Seal-Server15Attempt.py')
    records={}
    for name in names:
        raw=git(cache,'show',a.producer_root+':'+prefix+name);ast.parse(raw);(source/name).write_bytes(raw)
        records[name]=dict(workspace_path=prefix+name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
    assert Path(__file__).read_bytes().replace(b'\r\n',b'\n')==git(cache,'show',a.producer_root+':'+prefix+Path(__file__).name)
    sys.path[:0]=[str(source),str(SDK)]
    import host_runtime_control as c
    tests=load(source/'test_host_runtime_control.py','bound_runtime_tests');suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
    with (out/'tests.log').open('x')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    test_report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),passed=result.wasSuccessful())
    write(out/'tests.json',test_report);assert result.wasSuccessful() and result.testsRun==12 and not result.skipped
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,digest_json
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    seal=load(source/'Seal-Server15Attempt.py','bound_runtime_publisher_seal');seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    transport_path=EXCHANGE/'Runtime/b80d969b-01/transport.json';transport=read(transport_path)
    assert transport['compiled_root_commit']==c.ROOT and transport['preparation_complete']
    admitted=DATA/'NativeChecks'/c.metadata_label('AQUA3060')/'runtime.json'
    fingerprint=read(admitted)['runtime_fingerprint']
    assert len(fingerprint)==64
    assert source_closure(SDK)==transport['compiled_source_closure']
    raw=(SDK/c.CONDITION).read_bytes().replace(b'\r\n',b'\n');condition=json.loads(raw)
    assert condition['role']=='prealigned_frozen_control' and condition['plasticity_enabled']is False and len(condition['source_isi_s'])==4
    condition_record=dict(workspace_path=c.CONDITION,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
    metadata={}
    for node,tag in c.NODES.items():
        name=c.metadata_label(node)
        pointer=DATA/'Seals'/name/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=2**30,maximum_files=2000))
        proof=read(pointer);native=DATA/proof['attempt_relative'];nv=read(native/'result.json');process=read(native/'native-gate/process/result.json')
        assert proof['status']['native_checks_passed'] and nv['expected_cases']==33 and nv['runtime_fingerprint']==fingerprint
        assert process['all_processes_closed'] and not process['descendants_terminated'] and process['runtime_provenance']=='loaded_files_captured'
        metadata[node]=pointer
    assert shutil.disk_usage(DATA).free>=64*c.GIB+3*c.LIMITS['reserved_bytes']
    registry=CTL/'host-runtime-control-primary-capacity-v1'
    assert not registry.exists(),'bound_control_pool_already_prepared'
    pool=DiskCapacity.create(registry,DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154','CC129017',96*c.GIB)
    requests=[dict(attempt_id='host-control-b80d969b-'+tag+'-01',case_id='host_runtime_m4_'+tag,
        root_commit=a.producer_root,amount=c.LIMITS['reserved_bytes'],owner_nonce=str(uuid.uuid4()),purpose='native')for tag in c.NODES.values()]
    tickets=pool.reserve_many(requests);exchange=EXCHANGE/'Control/host-runtime-control-226-01';assert not exchange.exists();exchange.mkdir(parents=True)
    claims=DATA/'Claims/HostRuntimeControl';claims.mkdir(parents=True,exist_ok=True)
    def ref(path):return dict(archive_relative=path.relative_to(DATA).as_posix(),**record(path))
    generated=[]
    for node,tag in c.NODES.items():
        attempt='host-control-b80d969b-'+tag+'-01'
        identity=dict(execution_node=node,execution_profile=c.PROFILE,compiled_root_commit=c.ROOT,
            runtime_fingerprint=fingerprint,
            expected_test_ids=[c.TEST],condition_record=condition_record)
        primary=claims/(digest_json(identity)+'.json')
        write(primary,dict(kind='axone_host_runtime_control_primary_claim',execution_node=node,attempt_id=attempt,
            producer_root_commit=a.producer_root,contract_identity=identity))
        contract=dict(kind='axone_host_runtime_serial_control_contract',schema_version=1,execution_node=node,
            execution_profile=c.PROFILE,compiled_root_commit=c.ROOT,expected_test_ids=[c.TEST],condition_record=condition_record,
            plasticity_enabled=False,scientific_matrix_executed=False,maximum_parallel_workers=1,execution_limits=c.LIMITS,
            attempt_id=attempt,case_id='host_runtime_m4_'+tag,producer_root_commit=a.producer_root,
            producer_records=[records[n]for n in c.PRODUCERS],runtime_fingerprint=identity['runtime_fingerprint'],
            runtime_transport_sha256=record(transport_path)['sha256'],primary_identity=identity,primary_claim=ref(primary),
            capacity_ticket=ref(tickets[attempt]),metadata_pointer=ref(metadata[node]))
        c.validate(contract,node,fingerprint);write(exchange/(tag+'.json'),contract)
        target=out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/host-runtime-control-v1'/(tag+'.json')
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((exchange/(tag+'.json')).read_bytes());generated.append(dict(workspace_path=target.relative_to(out/'generated').as_posix(),**record(target)))
    summary=dict(kind='axone_host_runtime_control_preparation',complete=True,producer_root_commit=a.producer_root,
        compiled_root_commit=c.ROOT,models_executed=False,source_tests=test_report,new_primary_claims=3,
        capacity_reserved_bytes=9*c.GIB,generated=generated,scientific_execution_authorized=False)
    write(out/'result.json',summary);print(json.dumps(summary))
if __name__=='__main__':main()
