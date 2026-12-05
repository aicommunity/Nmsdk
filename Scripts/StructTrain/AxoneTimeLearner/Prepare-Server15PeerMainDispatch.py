"""Atomically claim and publish one unchanged ten-case group after real admission."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,shutil,socket,subprocess,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import peer_main_evaluation as p
import peer_main_publication as pub
import qualified_axone_runtime as q
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe');GIB=1024**3
def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--group',type=int,required=True);parser.add_argument('--node',choices=p.NODES,required=True)
    parser.add_argument('--producer-root',required=True);parser.add_argument('--legacy-handoff',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    p.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','publisher_authority');sys.path.insert(0,str(SDK));os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_claim as claims
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    spec=importlib.util.spec_from_file_location('peer_main_publish_seal',Path(__file__).parent/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    seal.root_identity(DATA,pub.ARCHIVE)
    def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
    out=a.output.resolve();p.need(out.is_relative_to(CTL)and not out.exists(),'publisher_fresh_output');out.mkdir()
    # This authority lock protects publication/claims only; host physics locks
    # remain independent so ready groups can run on all three machines.
    with exclusive_dispatch(CTL/'peer-main-central-publication.lock'):
        records=[];own=Path(__file__).parent
        for name in (*p.PRODUCERS,'peer_main_publication.py','Prepare-Server15PeerMainDispatch.py','Finalize-Server15PeerMainGroup.py'):
            raw=(own/name).read_bytes().replace(b'\r\n',b'\n');p.need(raw==git(CACHE,'show',a.producer_root+':Scripts/StructTrain/AxoneTimeLearner/'+name),'publisher_actual_published_code')
            if name in p.PRODUCERS:records.append(p.reference_record(raw,'Scripts/StructTrain/AxoneTimeLearner/'+name))
        original_plan=q.read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'));group=pub.group_identity(original_plan,a.group,a.node)
        first=original_plan['groups'][0]['condition_ids'];selector=q.read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'));allids=sorted(selector['configurations'])
        technical_path=CTL/'main-p6-timeout-technical-review-225-01/technical-review.json';review=q.read(technical_path);p.review_valid(review,first)
        handoff_path=a.legacy_handoff.resolve(strict=True);handoff=q.read(handoff_path)
        pub.handoff_valid(handoff)
        for r in [handoff['legacy_owner'],handoff['source_producer'],handoff['task_probe_producer'],
            *[v['source']for v in handoff['owned_job_closures']],*[v['record']for v in handoff['original_native_closures']]]:pub.checked_file_record(r)
        for key,name in (('source_producer','Read-Server15PeerMainLegacyHandoff.py'),('task_probe_producer','Read-Server15PeerMainLegacyTasks.ps1')):
            raw=pub.checked_file_record(handoff[key]).read_bytes().replace(b'\r\n',b'\n')
            p.need(raw==git(CACHE,'show',a.producer_root+':Scripts/StructTrain/AxoneTimeLearner/'+name),'publisher_actual_handoff_code')
        p.need(handoff_path.is_relative_to(CTL)and handoff['kind']=='axone_peer_main_exclusive_legacy_handoff'and handoff['finished']is True and handoff['complete']is True and
            handoff['legacy_waiter_terminal']is True and handoff['original_group_jobs_closed']is True and handoff['legacy_claims_released']is False,'publisher_real_handoff')
        context,metadata,numerical=pub.node_evidence(DATA,a.node,seal)
        selected=[];claim_registry=CTL/'main-evaluation-claims-v1'
        for case in group['condition_ids']:
            record=selector['configurations'][case];raw=(SDK/record['workspace_path']).read_bytes();p.need(p.reference_record(raw,record['workspace_path'])==record,'publisher_original_condition')
            original=json.loads(raw);decl_raw=git(CACHE/'Bin','show',pub.DECLARATION_BIN+':'+pub.DECLARATIONS[len('Bin/'):]+case+'.json');decl=json.loads(decl_raw)
            p.condition_valid(decl,original,record,original_plan['groups'][a.group],allids.index(case),review,first)
            key,_=claims.primary_identity(case,original['training_binding']);attempt=p.label(decl['ordinal'])
            p.need(not(claim_registry/key).exists()and not(DATA/'NativeChecks'/attempt).exists()and
                not(DATA/'Claims/PeerMainEvaluation'/(key+'.json')).exists(),'publisher_never_claimed_or_started')
            for r in original['external_data_inputs']:p.need(q.record(r['path'])=={k:r[k]for k in('bytes','sha256')},'publisher_original_external_bytes')
            selected.append((case,original,decl,decl_raw))
        amount=sum(d['execution_limits']['maximum_primary_bytes']+GIB for _,_,d,_ in selected)
        p.need(shutil.disk_usage(DATA).free>=64*GIB+amount,'publisher_free_disk')
        registry=CTL/'peer-main-primary-capacity-v1'
        pool=DiskCapacity(registry)if registry.exists()else DiskCapacity.create(registry,DATA,pub.ARCHIVE,'CC129017',768*GIB)
        tickets=pool.reserve_many([dict(attempt_id=p.label(d['ordinal']),case_id=case,root_commit=a.producer_root,
            amount=d['execution_limits']['maximum_primary_bytes']+GIB,owner_nonce=str(uuid.uuid4()),purpose='native')for case,_,d,_ in selected])
        label=f'peer-main-b80d969b-g{a.group:02d}-{pub.NODES[a.node]}-01';exchange=EXCHANGE/'Control'/label
        p.need(not exchange.exists(),'publisher_no_republication');exchange.mkdir(parents=True)
        declarations=DATA/'Dispatch/PeerMainEvaluation'/label;declarations.mkdir(parents=True)
        shutil.copy2(technical_path,declarations/'technical-review.json');shutil.copy2(handoff_path,declarations/'legacy-handoff.json')
        claims_dir=DATA/'Claims/PeerMainEvaluation';claims_dir.mkdir(parents=True,exist_ok=True)
        result=dict(kind='axone_peer_main_dispatched_group_contract',schema_version=1,compiled_root_commit=p.ROOT,producer_root_commit=a.producer_root,
            execution_node=a.node,group_ordinal=a.group,capacity_registry=str(registry),contracts=[],native_execution_requires_config_publication=True,
            training_repeated=False,original_g00_repeated=False,declared_condition_bin_commit=pub.DECLARATION_BIN)
        generated=out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/peer-main-dispatch-v1'/f'g{a.group:02d}'
        generated.mkdir(parents=True)
        for i,(case,original,decl,decl_raw)in enumerate(selected):
            attempt=p.label(decl['ordinal']);claim=claims.acquire(claim_registry,case,original['training_binding'],p.ROOT,attempt)
            key,_=claims.primary_identity(case,original['training_binding']);copy=claims_dir/(key+'.json');shutil.copy2(claim,copy)
            decl_path=declarations/(case+'.json');decl_path.write_bytes(decl_raw)
            value=pub.make_contract(original,decl,review,first,node=a.node,producer_root=a.producer_root,producer_records=records,
                metadata=metadata,numerical=numerical,claim=pub.reference(DATA,copy),ticket=pub.reference(DATA,tickets[attempt]),
                execution_declaration=pub.reference(DATA,decl_path),technical_review=pub.reference(DATA,declarations/'technical-review.json'),
                handoff=pub.reference(DATA,declarations/'legacy-handoff.json'),fingerprint=context['runtime']['runtime_fingerprint'])
            path=exchange/(str(i).zfill(3)+'.json');write(path,value);shutil.copy2(path,generated/path.name)
            result['contracts'].append(dict(case_id=case,filename=path.name,**q.record(path)))
        write(exchange/'index.json',result);shutil.copy2(exchange/'index.json',generated/'index.json')
        write(out/'result.json',dict(kind='axone_peer_main_group_preparation',complete=True,models_executed=False,group_ordinal=a.group,execution_node=a.node,
            producer_root_commit=a.producer_root,primary_claims_created=10,contract_directory=str(exchange),generated_directory=str(generated),
            configuration_git_publication_required_before_execution=True))

if __name__=='__main__':main()
