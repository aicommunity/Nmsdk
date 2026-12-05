"""Poll published first-execution tickets; the unchanged group owns all Native Jobs."""
import argparse,ctypes,hashlib,importlib.util,json,os,shutil,socket,subprocess,sys,time,traceback,uuid
from pathlib import Path
sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SCIENCE=CTL/'qualified-science234-source-01';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
OWN=Path(__file__).resolve().parent;sys.path[:0]=[str(OWN),str(SCIENCE),str(SDK)]
import peer_main_queue as queue
import peer_main_evaluation as p
import qualified_axone_runtime as q
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
GIB=1024**3

def atomic(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--probe-only',action='store_true');a=parser.parse_args()
    node=socket.gethostname().upper();queue.need(os.name=='nt'and node in queue.NODES,'poller_actual_node');tag=queue.NODES[node]
    out=a.output.resolve();queue.need(out.is_relative_to(CTL)and not out.exists(),'poller_fresh_output');out.mkdir()
    git=Path(r'C:\Program Files\Git\cmd\git.exe')if tag!='n15'else Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    os.environ['PATH']=str(git.parent)+';'+os.environ.get('PATH','')
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'if tag=='n15'else r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    exchange=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange'if tag=='n15'else r'Y:\Nmsdk-AxoneTimeLearner-Exchange').resolve(strict=True)
    spec=importlib.util.spec_from_file_location('queue_node_volume',SCIENCE/'Seal-Server15Attempt.py'if tag=='n15'else SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-AxoneMetadataWorker.py')
    guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
    if tag=='n15':guard.root_identity(data,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    else:guard.verify_shared_volume(data)
    manifest=q.read(OWN/'source.json')
    for r in manifest['files']:queue.need(q.record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')},'poller_source_bytes')
    plan_path=exchange/'Control/peer-main-queue-v1/plan.json';plan=q.read(plan_path)
    original=q.read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'));queue.need(plan==queue.declaration(original),'poller_exact_plan')
    if not a.probe_only:
        admission=q.read(exchange/'Control/peer-main-queue-v1/source-qualification.json')
        queue.need(admission['complete']is True and admission['queue_source_commit']==manifest['producer_source_commit']and
            admission['plan_record']==q.record(plan_path)and admission['tests_passed']==9,'poller_actual_queue_qualification')
    context=q.load('main_peers',node,data,dict(archive_relative='Seals/'+q.metadata_label('main_peers',node)+'/pointer.archive.json',**q.record(data/'Seals'/q.metadata_label('main_peers',node)/'pointer.archive.json')))
    index=q.read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'))
    limits=[q.read(SDK/r['workspace_path'])['execution_limits']for r in index['configurations'].values()]
    minimum_c=max(v['minimum_free_bytes']for v in limits)+10*max(v['maximum_primary_bytes']for v in limits)+10*sum(v['bytes']for v in context['files'].values())+128*1024**2
    minimum_e=64*GIB+10*max(v['maximum_primary_bytes']for v in limits)
    shared=exchange/'Control/peer-main-queue-v1'/tag;shared.mkdir(parents=True,exist_ok=True)
    claims=CTL/'main-peer-queue-executions-v1';claims.mkdir(exist_ok=True)
    state=dict(kind='axone_peer_main_queue_node',execution_node=node,finished=False,complete=False,models_executed_by_poller=False,
        compiled_root_commit=p.ROOT,queue_source_commit=manifest['producer_source_commit'],scientific_producer_root=queue.SCIENCE_PRODUCER,groups=[])
    def save():atomic(out/'result.json',state)
    def availability():
        value=dict(kind='axone_peer_main_queue_node_availability',execution_node=node,queue_source_commit=manifest['producer_source_commit'],
            runtime_fingerprint=context['runtime']['runtime_fingerprint'],utc_unix=time.time(),minimum_c_bytes=minimum_c,minimum_archive_bytes=minimum_e,
            free_c_bytes=shutil.disk_usage('C:/').free,free_archive_bytes=shutil.disk_usage(data).free,**memory())
        value['ready']=value['free_c_bytes']>=minimum_c and value['free_archive_bytes']>=minimum_e and value['available_physical_bytes']>=15*GIB
        atomic(shared/'availability.json',value);state['last_availability']=value;save();return value
    save()
    try:
        with exclusive_dispatch(CTL/('main-peer-queue-node-'+tag+'.lock')):
            availability()
            if a.probe_only:state.update(complete=True,phase='read_only_node_probe');return 0
            deadline=time.monotonic()+14*86400
            while time.monotonic()<deadline:
                available=availability();tickets=sorted(shared.glob('g[0-9][0-9].json'))
                for ticket_path in tickets:
                    ticket=q.read(ticket_path);group=ticket['group_ordinal'];name=ticket['group_name']
                    queue.need(type(group)is int and 4<=group<=25 and ticket['kind']=='axone_peer_main_queue_execution_ticket'and
                        ticket['execution_node']==node and ticket['queue_source_commit']==manifest['producer_source_commit']and
                        ticket['scientific_producer_root']==queue.SCIENCE_PRODUCER and ticket['compiled_root_commit']==p.ROOT and
                        name==f'peer-main-b80d969b-g{group:02d}-{tag}-01'and ticket['condition_ids']==plan['groups'][group-1]['condition_ids'],'poller_exact_ticket')
                    claim=claims/(name+'.json')
                    if claim.exists():
                        previous=q.read(claim);closed=Path(previous['output'])/'result.json'
                        queue.need(previous['group_name']==name and previous['execution_node']==node and
                            Path(previous['output']).is_relative_to(CTL)and closed.exists()and q.read(closed).get('finished')is True and
                            q.read(closed).get('group_exit_observed')is True,'poller_existing_claim_is_not_a_retry')
                        continue
                    if not available['ready']or deadline-time.monotonic()<132000:continue
                    contract=exchange/'Control'/name;actual=q.read(contract/'index.json');p.publication_valid(q.read(contract/'publication.json'),actual,q.record(contract/'index.json'))
                    queue.need(q.record(contract/'index.json')==ticket['index_record']and q.record(contract/'publication.json')==ticket['publication_record'],'poller_immutable_publication')
                    work=out/name;work.mkdir();row=dict(group_ordinal=group,group_name=name,finished=False,group_exit_observed=False,output=str(work),ticket_record=q.record(ticket_path))
                    with claim.open('x')as f:json.dump(dict(row,execution_node=node,queue_source_commit=manifest['producer_source_commit']),f,indent=2);f.write('\n')
                    state['groups'].append(row);save();atomic(work/'result.json',row);atomic(shared/(f'g{group:02d}-observation.json'),row)
                    args=[sys.executable,'-I','-S','-B',str(SCIENCE/'Run-AxonePeerMainEvaluationGroup.py'),'--contract-directory',str(contract)]
                    with(work/'stdout.log').open('xb')as stdout,(work/'stderr.log').open('xb')as stderr:
                        process=subprocess.Popen(args,stdout=stdout,stderr=stderr,creationflags=0x08000000)
                        api=_Windows();handle=int(process._handle);row.update(pid=process.pid,arguments=args)
                        try:row['process_identity']=api.identity(handle)
                        except OSError:row['auxiliary_image_query']='not_captured_before_fast_exit'
                        atomic(work/'result.json',row);atomic(shared/(f'g{group:02d}-observation.json'),row);save()
                        while process.poll()is None:
                            # The retained process handle, not a stale PID, controls observation.
                            time.sleep(5)
                        times=exited_process_times(api,handle)
                        if'process_identity'in row:queue.need(times['creation_filetime']==row['process_identity']['creation_filetime'],'poller_retained_handle_identity')
                    row.update(finished=True,group_exit_observed=True,returncode=process.returncode,process_times=times)
                    actual_group=data/'Experiments'/name/'result.json'
                    row['consolidated_closed_group']=actual_group.exists()and q.read(actual_group).get('all_owned_worker_jobs_closed')is True
                    atomic(work/'result.json',row);atomic(shared/(f'g{group:02d}-observation.json'),row);save()
                    if process.returncode!=0 or not row['consolidated_closed_group']:
                        state.update(phase='closed_group_requires_review_no_automatic_model_retry');return 1
                if(shared/'queue-complete.json').exists():
                    done=q.read(shared/'queue-complete.json');queue.need(done.get('complete')is True and done.get('compiled_root_commit')==p.ROOT,'poller_terminal_queue');state['complete']=True;return 0
                time.sleep(30)
            state['phase']='metadata_observation_deadline_no_new_scientific_claim';return 1
    except Exception:state['error']=traceback.format_exc();return 1
    finally:state['finished']=True;save();atomic(shared/'node-result.json',state)

if __name__=='__main__':raise SystemExit(main())
