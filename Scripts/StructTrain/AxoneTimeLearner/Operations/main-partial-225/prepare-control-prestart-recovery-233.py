"""Preserve 44 claims/tickets and republish only proven pre-C++ metadata failures."""
import copy,hashlib,json,os,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SOURCE=CTL/'qualified-control233-source-02';out=CTL/'qualified-control233-prestart-publication-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(SOURCE))
import qualified_axone_runtime as q
import qualified_runtime_control as c
from qualified_control_prestart import PROOF,ORIGINAL
state=dict(kind='axone_qualified_control_finite_prestart_publication',finished=False,complete=False,models_executed=False,new_primary_claims_created=0)
def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def ref(path):return dict(archive_relative=path.relative_to(DATA).as_posix(),**q.record(path))
save()
try:
    qualification=q.read(CTL/'control-inventory233-source-qualification-02/result.json');assert qualification['complete']and not qualification['models_executed']
    manifest=q.read(SOURCE/'source.json');new=manifest['producer_source_commit']
    records=[]
    for name in c.PRODUCERS:
        raw=(SOURCE/name).read_bytes();records.append(dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+name,
            canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    proof=dict(kind='axone_qualified_control_inventory_prestart_recovery',complete=False,models_executed=False,all_native_attempts_not_started=False,
        original_source_commit=ORIGINAL,new_source_commit=new,primary_claims_released=False,execution_limits_modified=False,cases=[],failures=[])
    evidence=DATA/'Dispatch/QualifiedRuntimeControl';evidence.mkdir(parents=True,exist_ok=True)
    # AQ stopped in q.load; no stage/registry/receipt was ever created.
    old=q.read(CTL/'qualified-controls232-server15-sequence-01/result.json');assert old['finished']and not old['complete']and len(old['phases'])==1
    job=old['phases'][0]['native_group_owned_job'];assert job['all_processes_closed']and job['execution']=='process_error'and not job['descendants_terminated']
    error=DATA/'Reviews/qualified232-b80d969b-serial-group-01/stderr.log';assert 'qualified_axone_runtime_unchanged_cpp_runtime'in error.read_text()
    assert not Path(r'C:\Projects\nmsdk-axone-staging\qc-b80d969b-n15-group-01-serial').exists()
    proof['failures'].append(dict(execution_node='AQUA3060',closed_worker=job,stderr=ref(error),expected_error='qualified_axone_runtime_unchanged_cpp_runtime'))
    for node,tag in (('MINIPC','n08'),('RYZEN7-5825U','n14')):
        group=DATA/'Experiments'/('qc-b80d969b-'+tag+'-group-01-serial');result=q.read(group/'result.json');run=result['group_result']
        assert result['finished']and not result['complete']and result['all_owned_worker_jobs_closed']and result['archive_drive']['released']and not(group/'registry/groups'/run['group_id']/'release.json').exists()
        job=run['workers']['serial'];assert job['execution']=='process_error'and job['validity']=='valid'and job['returncode']==1 and job['all_processes_closed']and not job['descendants_terminated']
        error=group/'registry/groups'/run['group_id']/'w0/stderr.log';assert 'group_registry_path_alias'in error.read_text()
        proof['failures'].append(dict(execution_node=node,closed_worker=job,stderr=ref(error),expected_error='group_registry_path_alias'))
    bundles=[]
    for root,node in (('b80d969b','AQUA3060'),('63e99adf','AQUA3060'),('b80d969b','MINIPC'),('b80d969b','RYZEN7-5825U')):
        tag=c.NODES[node];original=EXCHANGE/'Control/qualified-runtime-controls-v1'/root/tag;index=q.read(original/'index.json')
        copies={}
        for role in ['serial']+['p'+str(i).zfill(2)for i in range(10)]:
            path=original/(role+'.json');value=q.read(path);c.need(q.record(path)==index['contracts'][role],'original_control_bytes')
            claim=q.reference(DATA,value['primary_claim']);ticket=q.reference(DATA,value['capacity_ticket'])
            assert value['producer_root_commit']==ORIGINAL and q.read(ticket)['root_commit']==ORIGINAL
            assert not claim.with_suffix('.started.json').exists()and not(DATA/'NativeChecks'/value['attempt_id']).exists()and not(DATA/'Seals'/value['attempt_id']).exists()
            proof['cases'].append(dict(attempt_id=value['attempt_id'],execution_node=node,primary_claim=value['primary_claim'],capacity_ticket=value['capacity_ticket'],
                original_configuration=dict(path=str(path),**q.record(path)),no_started_receipt=True,no_native_output=True))
            copies[role]=value
        bundles.append((root,tag,index,copies))
    assert len(proof['cases'])==44 and len({r['attempt_id']for r in proof['cases']})==44
    proof.update(complete=True,all_native_attempts_not_started=True);path=DATA/PROOF;write(path,proof)
    generated=out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/qualified-runtime-controls-v2'
    for root,tag,index,copies in bundles:
        target=EXCHANGE/'Control/qualified-runtime-controls-v2'/root/tag;target.mkdir(parents=True);new_index=copy.deepcopy(index)
        new_index.update(producer_root_commit=new,metadata_revision='inventory-and-canonical-ticket-v2',contracts={})
        for role,value in copies.items():
            value.update(producer_root_commit=new,producer_records=records,reservation_root_commit=ORIGINAL,
                prestart_recovery=ref(path),metadata_revision='inventory-and-canonical-ticket-v2')
            c.validate(value,value['execution_node']);write(target/(role+'.json'),value);new_index['contracts'][role]=q.record(target/(role+'.json'))
        write(target/'index.json',new_index);destination=generated/root/tag;destination.mkdir(parents=True)
        for file in target.glob('*.json'):(destination/file.name).write_bytes(file.read_bytes())
    state.update(complete=True,producer_source_commit=new,unchanged_native_attempts=44,unchanged_primary_claims=44,unchanged_capacity_tickets=44,
        generated_configuration_files=48,proof=ref(path),configuration_git_publication_required_before_execution=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
