"""Publish the ten missing-tail dispatch contracts only after real CPP51 and 1+10."""
import argparse,hashlib,importlib.util,json,os,shutil,socket,subprocess,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_axone_runtime as q
import retained_main_runtime_contract as c
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange');BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
GIB=1024**3
def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    c.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','publisher_authority')
    source=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf');sys.path.insert(0,str(source));os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    spec=importlib.util.spec_from_file_location('retained_dispatch_seal',Path(__file__).parent/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    out=a.output.resolve();c.need(out.is_relative_to(CTL)and not out.exists(),'publisher_fresh_output');out.mkdir()
    records=[];own=Path(__file__).parent;cache=Path(r'C:\Projects\nmsdk-axone-timelearner')
    for name in (*c.PRODUCERS,'Prepare-Server15RetainedMainDispatch.py','Run-Server15RetainedMainGroup.py'):
        raw=(own/name).read_bytes().replace(b'\r\n',b'\n')
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache),
            'show',a.producer_root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
        c.need(raw==published,'publisher_exact_git_blob')
        if name in c.PRODUCERS:records.append(dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    def ref(p):return dict(archive_relative=p.relative_to(DATA).as_posix(),**q.record(p))
    metadata=DATA/'Seals/engineering-retained51-63e99adf-01/pointer.archive.json'
    context=q.load('retained_main','AQUA3060',DATA,ref(metadata))
    numerical=DATA/'Seals/qc-63e99adf-n15-numerical-01/pointer.archive.json';q.numerical_admission(context,DATA,ref(numerical),seal)
    index=q.read(source/(BASE+'P6/retained-main-continuation-v1/index.json'));conditions=[]
    for r in index['configurations']:
        raw=q.member(source,r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        c.need(len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'publisher_condition')
        condition=json.loads(raw);old=q.read(source/condition['original_configuration_record']['workspace_path']);conditions.append((r,condition,old))
    c.need(len(conditions)==10 and sum(len(v['windows'])for _,v,_ in conditions)==547,'publisher_exact_ten_tails')
    claims=DATA/'Claims/RetainedMainWindow';claims.mkdir(parents=True,exist_ok=True)
    for _,condition,_ in conditions:
        key,_=c.identity(condition);c.need(not(claims/(key+'.json')).exists(),'publisher_existing_permanent_tail_claim')
    registry=CTL/'retained-main-tails-primary-capacity-v1';c.need(not registry.exists(),'publisher_existing_pool')
    amount=sum(old['execution_limits']['maximum_primary_bytes']+GIB for _,_,old in conditions)
    c.need(shutil.disk_usage(DATA).free>=64*GIB+amount+16*GIB,'publisher_aggregate_disk')
    pool=DiskCapacity.create(registry,DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154','CC129017',256*GIB)
    tickets=pool.reserve_many([dict(attempt_id=f'retained-main-63e99adf-{i:03d}-01',case_id=v['id'],root_commit=a.producer_root,
        amount=old['execution_limits']['maximum_primary_bytes']+GIB,owner_nonce=str(uuid.uuid4()),purpose='native')for i,(_,v,old)in enumerate(conditions)])
    exchange=EXCHANGE/'Control/retained-main-tails-230-01';c.need(not exchange.exists(),'publisher_fresh_contracts');exchange.mkdir(parents=True)
    generated=out/('generated/'+BASE+'execution/retained-main-tails-v1');generated.mkdir(parents=True)
    result=dict(kind='axone_retained_main_dispatch_preparation',complete=False,models_executed=False,compiled_root_commit=c.ROOT,
        producer_root_commit=a.producer_root,capacity_registry=str(registry),contracts=[],total_new_presentations=547,
        numerical_admission_pointer=ref(numerical),configuration_git_publication_required_before_execution=True)
    for i,(r,condition,old)in enumerate(conditions):
        key,identity=c.identity(condition);attempt=f'retained-main-63e99adf-{i:03d}-01';primary=claims/(key+'.json')
        write(primary,dict(kind='axone_retained_main_dispatch_claim',primary_identity=identity,execution_node='AQUA3060',attempt_id=attempt,producer_root_commit=a.producer_root))
        external={}
        for name in ('original_native_pointer','partial_analysis_pointer'):
            row=condition[name];external[name]={k:row[k]for k in('archive_relative','bytes','sha256')}
        for name in ('post_cal_archive','pre_test_lock','original_test0_trace','partial_analysis_result'):
            row=condition[name];external[name]=dict(archive_relative=row['data_relative_path'],bytes=row.get('stored_bytes',row.get('bytes')),sha256=row.get('stored_sha256',row.get('sha256')))
        # Include the authority marker in schema8's immutable input ledger.
        marker=DATA/'archive.root.json'
        c.need(marker.exists(),'publisher_archive_marker');external['archive_marker']=ref(marker)
        for row in external.values():q.reference(DATA,row)
        value=dict(kind='axone_retained_main_native_contract',schema_version=1,execution_node='AQUA3060',compiled_root_commit=c.ROOT,
            runtime_profile='retained_main',protocol_id=c.PROFILE,case_id=condition['id'],condition_record=r,expected_test_ids=[c.PREFIX+condition['id']],
            attempt_id=attempt,execution_limits=old['execution_limits'],maximum_new_presentations=len(condition['windows']),maximum_parallel_native_workers=10,
            primary_identity=identity,primary_key=key,producer_root_commit=a.producer_root,runtime_fingerprint=context['runtime']['runtime_fingerprint'],
            producer_records=records,primary_claim=ref(primary),capacity_ticket=ref(tickets[attempt]),metadata_pointer=ref(metadata),
            numerical_admission_pointer=ref(numerical),external_data_inputs=external)
        c.validate(value,condition,old,r,i,'AQUA3060');path=exchange/(str(i).zfill(3)+'.json');write(path,value);shutil.copy2(path,generated/path.name)
        result['contracts'].append(dict(ordinal=i,case_id=condition['id'],filename=path.name,**q.record(path)))
    result['complete']=True;write(exchange/'index.json',result);shutil.copy2(exchange/'index.json',generated/'index.json');write(out/'result.json',result)

if __name__=='__main__':main()
