"""Run ten first P6 executions in private AX staging, then consolidate closure."""
import argparse,contextlib,importlib.util,json,os,shutil,socket,sys,time,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import peer_main_evaluation as p
import peer_main_group_admission as admission
import qualified_axone_runtime as q
CTL=Path(r'C:\Projects\nmsdk-axone-control');GIB=1024**3;MIB=1024**2
def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--contract-directory',type=Path,required=True)
    parser.add_argument('--consolidate-only',action='store_true');a=parser.parse_args();node=socket.gethostname().upper()
    p.need(os.name=='nt'and node in p.NODES,'group_actual_node');bundle=a.contract_directory.resolve(strict=True);index=q.read(bundle/'index.json')
    p.need(index['kind']=='axone_peer_main_dispatched_group_contract'and index['execution_node']==node and index['compiled_root_commit']==p.ROOT,'group_contract')
    p.publication_valid(q.read(bundle/'publication.json'),index,q.record(bundle/'index.json'))
    source=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
    git=Path(r'C:\Program Files\Git\cmd\git.exe')
    if node=='AQUA3060':git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    else:p.need(sys.version_info[:3]==(3,13,17)and Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),'group_private_python')
    os.environ['PATH']=str(git.parent)+';'+os.environ.get('PATH','');os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation
    from windows_group_coordinator import GroupRun
    from Scripts.StructTrain.AxoneTimeLearner.node_group_control import two_memory_samples,enough,copy_closed
    from node_archive_drive import archive_drive
    from shared_archive_reader import SharedArchiveReader
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'if node=='AQUA3060'else r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    seal=load('peer_group_archive_format',Path(__file__).parent/'Seal-Server15Attempt.py')
    guard=load('peer_group_volume_guard',source/'Scripts/StructTrain/AxoneTimeLearner/Run-AxoneMetadataWorker.py').verify_shared_volume
    def local_verify(path):seal.root_identity(path,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    verify=local_verify if node=='AQUA3060'else guard;verify(data)
    original_plan=q.read(source/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'));ordinal=index['group_ordinal']
    p.need(type(ordinal)is int and 1<=ordinal<=25,'group_no_g00');expected=original_plan['groups'][ordinal]['condition_ids']
    records=index['contracts'];p.need(len(records)==10 and [r['case_id']for r in records]==expected,'group_exact_original_ten')
    values=[];context=None
    for r in records:
        path=bundle/r['filename'];p.need(q.record(path)=={k:r[k]for k in('bytes','sha256')},'group_contract_bytes');v=q.read(path)
        if context is None:context=q.load('main_peers',node,data,v['metadata_pointer'])
        original=q.read(source/v['condition_record']['workspace_path']);decl=q.read(q.reference(data,v['execution_declaration']));review=q.read(q.reference(data,v['technical_review']))
        p.contract_valid(v,original,decl,review,original_plan['groups'][0]['condition_ids'])
        p.need(v['case_id']==r['case_id']and v['execution_node']==node and v['runtime_fingerprint']==context['runtime']['runtime_fingerprint'],'group_case_and_node')
        for row in v['producer_records']:
            raw=(Path(__file__).parent/Path(row['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
            p.need(p.reference_record(raw,row['workspace_path'])==row,'group_published_worker_source')
        values.append((path,v))
    reader=seal if node=='AQUA3060'else SharedArchiveReader(data,guard,seal)
    admission_mapping=contextlib.nullcontext()if node=='AQUA3060'else archive_drive(data,verify)
    with admission_mapping:q.numerical_admission(context,data,values[0][1]['numerical_admission_pointer'],reader)
    tag={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}[node];name=f'peer-main-b80d969b-g{ordinal:02d}-{tag}-01'
    local=Path(r'C:\Projects\nmsdk-axone-staging')/name;registry=CTL/name;central=data/'Experiments'/name
    def consolidate():
        state=q.read(local/'result.json');p.need(state['all_owned_worker_jobs_closed']is True and state['archive_drive']['released']is True,'group_closed_before_consolidation')
        for _,v in values:
            path=local/'NativeChecks'/v['attempt_id']
            if path.exists():copy_closed(path,data/'NativeChecks'/v['attempt_id'])
        central.mkdir(exist_ok=True)
        for filename in ('result.json','memory-before.json',*[r['case_id']+'-runtime.json'for r in records]):
            src=local/filename;dst=central/filename
            if dst.exists():p.need(q.record(src)==q.record(dst),'group_existing_consolidation_changed')
            else:shutil.copy2(src,dst)
        copy_closed(registry,central/'registry');return 0 if state['complete']else 1
    if a.consolidate_only:return consolidate()
    p.need(not local.exists()and not registry.exists()and not central.exists(),'group_no_native_retry')
    before=source_closure(source);p.need(before==context['runtime']['source_closure'],'group_exact_source')
    primary=sum(v['execution_limits']['maximum_primary_bytes']for _,v in values);runtime_bytes=sum(r['bytes']for r in context['files'].values())
    minimum_local=max(32*GIB,max(v['execution_limits']['minimum_free_bytes']for _,v in values))
    p.need(shutil.disk_usage(Path('C:/')).free>=minimum_local+primary+10*runtime_bytes+128*MIB and shutil.disk_usage(data).free>=64*GIB+primary,'group_aggregate_disk')
    for _,v in values:
        claim=q.reference(data,v['primary_claim']);p.need(not claim.with_suffix('.started.json').exists()and
            not(data/'NativeChecks'/v['attempt_id']).exists(),'group_never_started_primary')
    local.mkdir(parents=True);(local/'Runtime').mkdir();manifests={}
    for _,v in values:
        path=local/(v['case_id']+'-runtime.json');manifest=q.copy_runtime(context,local/'Runtime'/v['case_id'],git)
        manifest['execution_node']=node
        write(path,manifest);manifests[v['case_id']]=path
    state=dict(kind='axone_peer_main_group_execution',finished=False,complete=False,models_executed=None,group_ordinal=ordinal,
        compiled_root_commit=p.ROOT,execution_node=node,all_owned_worker_jobs_closed=False,local_staging_root=str(local),
        training_repeated=False,original_g00_repeated=False,local_staging_is_archive_authority=False)
    def save():(local/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save();reservation=None;group=None;mapping=None
    try:
        reservation=GroupReservation.create(registry,CTL/'local-evaluation-admission-worker.lock',disk_capacity_bytes=128*MIB,memory_capacity_bytes=13*GIB,
            coordinator_memory_bytes=512*MIB,minimum_free_memory_bytes=2*GIB,minimum_free_disk_bytes=minimum_local,maximum_workers=10,local_control_root=CTL)
        deadline=time.monotonic()+12*3600
        while True:
            try:reservation.__enter__();break
            except OSError:p.need(time.monotonic()<deadline,'group_host_slot_wait_limit');time.sleep(5)
        samples=two_memory_samples();p.need(all(enough(s)for s in samples),'group_actual_memory');write(local/'memory-before.json',samples)
        workers=[];specifications={}
        for i,(path,v)in enumerate(values):
            limits=v['execution_limits'];case=v['case_id'];workers.append(dict(case_id=case,python=sys.executable,
                entry=str(Path(__file__).parent/'Run-AxonePeerMainEvaluationWorker.py'),arguments=['--contract',str(path),'--local-data',str(local),
                    '--runtime-manifest',str(manifests[case]),'--native-group-ticket','../native-'+str(i)+'.json'],
                memory_bytes=1280*MIB,maximum_processes=8,maximum_wall_seconds=limits['maximum_wall_seconds']+600))
            specifications[case]=dict(source_root=str(source),source_root_commit=p.ROOT,data_root=str(local),archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                runtime=str(local/'Runtime'/case),protocol=str(source/admission.INDEX),test_id=v['expected_test_ids'][0],
                output=str(local/'NativeChecks'/v['attempt_id']),memory_bytes=limits['maximum_memory_bytes'],wall_seconds=limits['maximum_wall_seconds'])
        mapping_context=contextlib.nullcontext(dict(released=True,preexisting_local_authority=True))if node=='AQUA3060'else archive_drive(data,verify)
        with mapping_context as mapping:
            with GroupRun(reservation,workers,128*MIB,before_workers=lambda r,m:admission.prepare_tickets(r,m,specifications))as group:state['group_result']=group.wait()
        state.update(all_owned_worker_jobs_closed=state['group_result']['all_owned_worker_jobs_closed'],archive_drive=mapping)
        p.need(state['all_owned_worker_jobs_closed']is True and mapping['released']is True,'group_and_alias_closed')
        outcomes=[q.read(local/'NativeChecks'/v['attempt_id']/'result.json')for _,v in values]
        state['complete']=all(r['native_checks_passed']is True for r in outcomes)and state['group_result']['all_workers_completed']is True
        p.need(source_closure(source)==before and inventory(context['base'])==context['files'],'group_inputs_changed')
    except Exception:
        state['error']=traceback.format_exc()
        if group is not None and group.finished:state.update(group_result=group.result,all_owned_worker_jobs_closed=group.result['all_owned_worker_jobs_closed'])
        if mapping is not None:state['archive_drive']=mapping
    finally:
        if reservation is not None:reservation.__exit__()
    state['finished']=True;save()
    if state['all_owned_worker_jobs_closed']is True and state.get('archive_drive',{}).get('released')is True:return consolidate()
    return 1

if __name__=='__main__':raise SystemExit(main())
