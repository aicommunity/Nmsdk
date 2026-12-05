"""Run one serial or ten simultaneous, fixed M4 controls; consolidate on .15."""
import argparse,contextlib,hashlib,importlib.util,io,os,shutil,socket,sys,time,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_runtime_control as c
import qualified_axone_runtime as q
CTL=Path(r'C:\Projects\nmsdk-axone-control')

def load(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract-directory',type=Path,required=True)
    p.add_argument('--phase',choices=('serial','parallel'),required=True);p.add_argument('--consolidate-only',action='store_true');a=p.parse_args()
    node=socket.gethostname().upper();bundle=a.contract_directory.resolve(strict=True);index=c.read(bundle/'index.json')
    c.need(os.name=='nt'and index['execution_node']==node,'control_group_real_node')
    roles=['serial']if a.phase=='serial'else['p'+str(i).zfill(2)for i in range(10)]
    configs={role:bundle/(role+'.json')for role in roles};values={k:c.read(v)for k,v in configs.items()}
    for role,value in values.items():
        c.validate(value,node);c.producers(value,Path(__file__).parent)
        c.need(value['control_role']==role and q.record(configs[role])==index['contracts'][role],'control_group_contract')
    value=values[roles[0]];profile=value['runtime_profile'];root=value['compiled_root_commit']
    c.need(all(v['runtime_profile']==profile and v['runtime_fingerprint']==value['runtime_fingerprint']and
        v['producer_records']==value['producer_records']and v['producer_root_commit']==value['producer_root_commit']for v in values.values()),'control_group_one_runtime')
    source=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]
    sys.path[:0]=[str(source),str(source/c.SCRIPTS)]
    git=Path(r'C:\Program Files\Git\cmd\git.exe')
    if node=='AQUA3060':git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    else:c.need(sys.version_info[:3]==(3,13,17)and Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),'control_private_python')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',
        GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_LAZY_FETCH='1')
    os.environ['PATH']=str(git.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory,prepare_tickets
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation
    from windows_group_coordinator import GroupRun
    from node_archive_drive import archive_drive
    from Scripts.StructTrain.AxoneTimeLearner.node_group_control import two_memory_samples,enough,copy_closed
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'if node=='AQUA3060'else r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    guard=load(source/(c.SCRIPTS+'Run-AxoneMetadataWorker.py'),'qualified_group_archive_guard')
    if node=='AQUA3060':
        sealer=load(Path(__file__).parent/'Seal-Server15Attempt.py','qualified_group_archive')
        def verify(path):sealer.root_identity(path,c.ARCHIVE)
    else:verify=guard.verify_shared_volume
    verify(data);context=q.load(profile,node,data,value['metadata_pointer'])
    c.need(context['runtime']['runtime_fingerprint']==value['runtime_fingerprint'],'control_group_admitted_fingerprint')
    serial_label=c.label(profile,node,'serial')
    if a.phase=='parallel':
        pointer=data/'Seals'/(serial_label+'-analysis-01')/'pointer.archive.json';proof=c.read(pointer)
        c.need(proof['status']['analysis_complete']is True and proof['status']['role']=='analysis','control_group_serial_reader_required')
        report=c.read(data/proof['attempt_relative']/'result.json')
        native_path=q.control_native_pointer(data,serial_label)if value.get('metadata_revision')=='archive-role-v3'else data/'Seals'/serial_label/'pointer.archive.json'
        native=c.read(native_path)
        c.need(report['kind']=='axone_local_feedback_m4_control_analysis'and report['analysis_complete']is True and report['windows']==9 and
            report['samples_per_window']==30001 and report['source_commit']==root and
            report['native_manifest_sha256']==native['manifest']['sha256']and len(report['trace_pairs'])==9 and
            all(pair[k]['bytewise_equal']is True and pair[k]['rows']==30001 for pair in report['trace_pairs']for k in('trace','feedback_trace')),'control_group_serial_all_samples')
        # Seal manifest hashes are checked independently, including peer-accessible paths.
        for ptr in (proof,native):
            manifest=q.member(data,ptr['manifest_relative']);c.need(q.record(manifest)==ptr['manifest'],'control_serial_manifest')
            folder=q.member(data,ptr['attempt_relative'])
            for name,r in c.read(manifest)['files'].items():c.need(q.record(q.member(folder,name))==r,'control_serial_file')
    group_label=serial_label.replace('-serial-','-group-')+'-'+a.phase
    if value.get('metadata_revision')=='inventory-and-canonical-ticket-v2':group_label+='-metadata-v2'
    if value.get('metadata_revision')=='archive-role-v3':group_label+='-metadata-v3'
    local=Path(r'C:\Projects\nmsdk-axone-staging')/group_label;registry=CTL/group_label
    central=data/'Experiments'/group_label
    def consolidate():
        state=c.read(local/'result.json');c.need(state['all_owned_worker_jobs_closed']is True and state['archive_drive']['released']is True,'control_closed_before_copy')
        for v in values.values():
            original=local/'NativeChecks'/v['attempt_id']
            if original.exists():copy_closed(original,data/'NativeChecks'/v['attempt_id'])
        central.mkdir(exist_ok=True)
        for name in ('result.json','memory-before.json',*[r+'-runtime.json'for r in roles]):
            path=local/name;target=central/name
            if target.exists():c.need(q.record(target)==q.record(path),'control_existing_summary_changed')
            else:shutil.copy2(path,target)
        copy_closed(registry,central/'registry')
        return 0 if state['complete']else 1
    if a.consolidate_only:return consolidate()
    c.need(not local.exists()and not registry.exists()and not central.exists(),'control_no_group_retry')
    before=source_closure(source);c.need(before==context['runtime']['source_closure'],'control_group_source')
    raw=(source/c.CONDITION).read_bytes().replace(b'\r\n',b'\n')
    for v in values.values():c.need(v['condition_record']==dict(workspace_path=c.CONDITION,canonical_lf_bytes=len(raw),
        canonical_lf_sha256=hashlib.sha256(raw).hexdigest()),'control_group_condition')
    runtime_bytes=sum(r['bytes']for r in context['files'].values())
    c.need(shutil.disk_usage(Path('C:/')).free>=c.LIMITS['minimum_local_free_bytes']+len(roles)*(runtime_bytes+c.LIMITS['maximum_primary_bytes'])and
        shutil.disk_usage(data).free>=c.LIMITS['minimum_archive_free_bytes']+len(roles)*c.LIMITS['reserved_primary_bytes'],'control_group_disk')
    local.mkdir(parents=True);(local/'Runtime').mkdir();manifests={}
    for role in roles:
        manifests[role]=local/(role+'-runtime.json');c.write(manifests[role],q.copy_runtime(context,local/'Runtime'/role,git))
    state=dict(kind='axone_qualified_runtime_control_group',finished=False,complete=False,models_executed=None,
        compiled_root_commit=root,execution_node=node,phase=a.phase,all_owned_worker_jobs_closed=False,scientific_matrix_executed=False)
    def save():(local/'result.json').write_text(__import__('json').dumps(state,indent=2)+'\n')
    save();run=None;mapping=None;reservation=None
    try:
        reservation=GroupReservation.create(registry,CTL/'local-evaluation-admission-worker.lock',disk_capacity_bytes=c.LIMITS['group_metadata_bytes'],
            memory_capacity_bytes=c.LIMITS['aggregate_memory_bytes'],coordinator_memory_bytes=c.LIMITS['coordinator_memory_bytes'],
            minimum_free_memory_bytes=c.LIMITS['minimum_free_memory_bytes'],minimum_free_disk_bytes=c.LIMITS['minimum_local_free_bytes'],
            maximum_workers=len(roles),local_control_root=CTL)
        deadline=time.monotonic()+12*3600
        while True:
            try:reservation.__enter__();break
            except OSError:
                c.need(time.monotonic()<deadline,'control_group_host_slot_deadline');time.sleep(5)
        samples=two_memory_samples();c.need(all(enough(s)for s in samples),'control_group_real_memory_capacity');c.write(local/'memory-before.json',samples)
        workers=[];specs={}
        for i,role in enumerate(roles):
            v=values[role];workers.append(dict(case_id=role,python=sys.executable,entry=str(Path(__file__).parent/'Run-AxoneQualifiedRuntimeControl.py'),
                arguments=['--contract',str(configs[role]),'--local-data',str(local),'--runtime-manifest',str(manifests[role]),
                    '--native-group-ticket','../native-'+str(i)+'.json'],memory_bytes=c.LIMITS['worker_memory_bytes'],maximum_processes=8,
                maximum_wall_seconds=c.LIMITS['worker_wall_seconds']))
            specs[role]=dict(source_root=str(source),source_root_commit=root,data_root=str(local),archive_id=c.ARCHIVE,
                runtime=str(local/'Runtime'/role),protocol=str(source/(c.BASE+'protocols/P5-local-m4-observer-control-v3.json')),
                test_id=c.TEST,output=str(local/'NativeChecks'/v['attempt_id']),memory_bytes=c.LIMITS['native_memory_bytes'],wall_seconds=c.LIMITS['native_wall_seconds'])
        mapping_context=contextlib.nullcontext(dict(released=True,preexisting_local_authority=True))if node=='AQUA3060'else archive_drive(data,verify)
        with mapping_context as mapping:
            with GroupRun(reservation,workers,c.LIMITS['group_metadata_bytes'],before_workers=lambda r,m:prepare_tickets(r,m,specs))as run:
                deadline=time.monotonic()+c.LIMITS['barrier_wall_seconds']
                while not all((run.directory/('ready-'+role+'.json')).exists()for role in roles):
                    c.need(time.monotonic()<deadline,'control_group_barrier_deadline');run.poll();c.need(not run.results,'control_worker_failed_before_barrier');time.sleep(.05)
                c.write(run.directory/'release.json',dict(kind='axone_qualified_runtime_control_release',group_id=run.manifest['group_id'],case_ids=roles))
                state['group_result']=run.wait();state['all_owned_worker_jobs_closed']=state['group_result']['all_owned_worker_jobs_closed']
        state['archive_drive']=mapping
        c.need(state['group_result']['all_workers_completed']is True and mapping['released']is True,'control_group_natural_workers')
        c.need(all(c.read(local/'NativeChecks'/v['attempt_id']/'result.json')['native_checks_passed']is True for v in values.values()),'control_group_native_failed')
        c.need(source_closure(source)==before and inventory(context['base'])==context['files'],'control_group_inputs_changed')
        state['complete']=True
    except Exception:
        state['error']=traceback.format_exc()
        if run is not None and run.finished:state.update(group_result=run.result,all_owned_worker_jobs_closed=run.result['all_owned_worker_jobs_closed'])
        if mapping is not None:state['archive_drive']=mapping
    finally:
        if reservation is not None:reservation.__exit__()
    state['finished']=True;save()
    if state['all_owned_worker_jobs_closed']is True and state.get('archive_drive',{}).get('released')is True:return consolidate()
    return 1

if __name__=='__main__':raise SystemExit(main())
