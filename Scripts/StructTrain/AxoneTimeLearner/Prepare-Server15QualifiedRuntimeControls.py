"""Publish eleven permanent controls for one explicitly qualified runtime/node."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,shutil,socket,subprocess,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_runtime_control as c
import qualified_axone_runtime as q
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile',choices=tuple(q.PROFILES),required=True)
    p.add_argument('--node',choices=tuple(c.NODES),required=True);p.add_argument('--producer-root',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    c.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','control_publisher_authority')
    label=q.metadata_label(a.profile,a.node);root=q.PROFILES[a.profile]['root'];source=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
    sys.path.insert(0,str(source));os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.TimeLearner.runtime import digest_json,source_closure
    spec=importlib.util.spec_from_file_location('qualified_control_publisher_seal',Path(__file__).parent/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal);seal.root_identity(DATA,c.ARCHIVE)
    out=a.output.resolve();c.need(out.is_relative_to(CTL)and not out.exists(),'control_publisher_fresh_output');out.mkdir()
    own=Path(__file__).parent;cache=Path(r'C:\Projects\nmsdk-axone-timelearner');records=[]
    for name in (*c.PRODUCERS,'Seal-Server15Attempt.py','Prepare-Server15QualifiedRuntimeControls.py','Finalize-Server15QualifiedRuntimeControls.py','Analyze-Server15QualifiedRuntimeAdmission.py'):
        raw=(own/name).read_bytes().replace(b'\r\n',b'\n')
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache),
            'show',a.producer_root+':'+c.SCRIPTS+name],creationflags=0x08000000)
        c.need(raw==published,'control_publisher_exact_git_blob')
        if name in c.PRODUCERS:records.append(dict(workspace_path=c.SCRIPTS+name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    pointer=DATA/'Seals'/label/'pointer.archive.json'
    with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=c.ARCHIVE,verify_pointer=pointer,maximum_bytes=2*c.GIB,maximum_files=2000))
    proof=c.read(pointer);folder=q.member(DATA,proof['attempt_relative']);actual=c.read(folder/'result.json');rt=c.read(folder/'runtime.json');job=c.read(folder/'native-gate/process/result.json')
    c.need(proof['status']['native_checks_passed']is True and actual['expected_cases']==q.PROFILES[a.profile]['cases']and
        actual.get('selected_test_id')is None and rt['source_closure']['root']['head']==root and
        job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and
        job['descendants_terminated']is False and job['runtime_provenance']=='loaded_files_captured'and job['cooperative_capture']=='completed','control_publisher_real_metadata')
    c.need(source_closure(source)['root']['head']==root,'control_publisher_local_source')
    raw=(source/c.CONDITION).read_bytes().replace(b'\r\n',b'\n');condition=json.loads(raw)
    c.need(condition['role']=='prealigned_frozen_control'and condition['plasticity_enabled']is False and len(condition['source_isi_s'])==4,'control_fixed_M4')
    condition_record=dict(workspace_path=c.CONDITION,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
    roles=['serial']+['p'+str(i).zfill(2)for i in range(10)];serial=c.label(a.profile,a.node,'serial');poolpath=CTL/('capacity-'+serial)
    c.need(not poolpath.exists()and shutil.disk_usage(DATA).free>=64*c.GIB+4*c.GIB,'control_publisher_capacity')
    pool=DiskCapacity.create(poolpath,DATA,c.ARCHIVE,'CC129017',8*c.GIB)
    tickets=pool.reserve_many([dict(attempt_id=c.label(a.profile,a.node,r),case_id=c.NODES[a.node]+'_'+root[:8]+'_'+r,
        root_commit=a.producer_root,amount=c.LIMITS['reserved_primary_bytes'],owner_nonce=str(uuid.uuid4()),purpose='native')for r in roles])
    exchange=EXCHANGE/'Control/qualified-runtime-controls-v1'/root[:8]/c.NODES[a.node];c.need(not exchange.exists(),'control_publisher_no_republish');exchange.mkdir(parents=True)
    claims=DATA/'Claims/QualifiedRuntimeControl';claims.mkdir(parents=True,exist_ok=True)
    def ref(p):return dict(archive_relative=p.relative_to(DATA).as_posix(),**q.record(p))
    index=dict(kind='axone_qualified_runtime_control_set',schema_version=1,execution_node=a.node,runtime_profile=a.profile,
        compiled_root_commit=root,producer_root_commit=a.producer_root,contracts={},capacity_registry=str(poolpath))
    for role in roles:
        attempt=c.label(a.profile,a.node,role);identity=c.identity(a.profile,a.node,role,rt['runtime_fingerprint']);primary=claims/(digest_json(identity)+'.json')
        c.write(primary,dict(kind='axone_qualified_runtime_control_claim',primary_identity=identity,execution_node=a.node,
            producer_root_commit=a.producer_root,attempt_id=attempt))
        value=dict(kind='axone_qualified_runtime_control_contract',schema_version=1,runtime_profile=a.profile,execution_node=a.node,
            compiled_root_commit=root,control_role=role,attempt_id=attempt,case_id=role,execution_limits=c.LIMITS,
            expected_test_ids=[c.TEST],plasticity_enabled=False,scientific_matrix_executed=False,producer_root_commit=a.producer_root,
            producer_records=records,runtime_fingerprint=rt['runtime_fingerprint'],condition_record=condition_record,primary_identity=identity,
            primary_claim=ref(primary),capacity_ticket=ref(tickets[attempt]),metadata_pointer=ref(pointer))
        c.validate(value,a.node);c.write(exchange/(role+'.json'),value);index['contracts'][role]=q.record(exchange/(role+'.json'))
    c.write(exchange/'index.json',index)
    generated=out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/qualified-runtime-controls-v1'/root[:8]/c.NODES[a.node]
    generated.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(exchange,generated)
    c.write(out/'result.json',dict(kind='axone_qualified_runtime_control_preparation',complete=True,models_executed=False,
        runtime_profile=a.profile,compiled_root_commit=root,execution_node=a.node,producer_root_commit=a.producer_root,
        new_primary_claims=11,capacity_reserved_bytes=11*c.LIMITS['reserved_primary_bytes'],contract_directory=str(exchange),
        generated_configuration_directory=str(generated),execution_requires_configuration_git_publication=True))

if __name__=='__main__':main()
