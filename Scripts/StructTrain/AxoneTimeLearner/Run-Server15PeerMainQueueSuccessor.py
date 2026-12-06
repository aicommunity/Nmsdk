"""Continue the fenced first-execution queue, retaining technical and scientific outcomes."""
import argparse,hashlib,importlib.util,json,os,shutil,socket,sys,time,traceback,uuid
from pathlib import Path
sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SCIENCE=CTL/'qualified-science234-source-01';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OWN=Path(__file__).resolve().parent
sys.path[:0]=[str(OWN),str(SCIENCE),str(SDK)]
import peer_main_pipeline_queue as queue
import peer_main_queue_successor as successor
import queue_authority_recovery as optional_reads
import peer_main_evaluation as p
import qualified_axone_runtime as q
import config_git_publication as gitpub
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe');GIB=1024**3

def small_read(path):
    path=Path(path);queue.need(path.stat().st_size<=1024**2,'metadata_size_budget')
    return q.read(path)


def atomic(path,value,new=False):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    if new:os.rename(tmp,path)
    else:os.replace(tmp,path)

optional=optional_reads.OptionalDocumentReader(small_read)
def read_optional(path):return optional.read(path)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    queue.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','authority')
    os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
    out=a.output.resolve();queue.need(out.is_relative_to(CTL)and not out.exists(),'fresh_authority_output');out.mkdir();(out/'indices').mkdir()
    manifest=small_read(OWN/'source.json')
    for r in manifest['files']:queue.need(q.record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')},'actual_queue_source')
    shared=EXCHANGE/'Control/peer-main-queue-v1';admission=small_read(shared/'source-qualification.json');plan=small_read(shared/'plan.json')
    queue.need(admission['complete']is True and admission['queue_source_commit']==manifest['original_queue_source_commit']and
        admission['plan_record']==q.record(shared/'plan.json')and admission['tests_passed']==9,'actual_source_qualification')
    queue.need(plan==queue.declaration(small_read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'))),'exact_frozen_plan')
    accepted=small_read(CTL/'technical-queue272-source-qualification-01/result.json')
    queue.need(accepted['finished']is True and accepted['complete']is True and accepted['source_tests_passed']==50 and
        accepted['actual_Windows_fence_fixtures']==2 and accepted['models_executed']is False and
        accepted['producer_source_commit']==manifest['producer_source_commit'],'qualified_successor_source')
    inventory_record=accepted['source_inventory']
    queue.need(q.record(inventory_record['path'])=={k:inventory_record[k]for k in('bytes','sha256')},'qualified_source_inventory')
    inventory=small_read(inventory_record['path'])
    actual={path.relative_to(OWN).as_posix():q.record(path)for path in OWN.rglob('*')if path.is_file()}
    queue.need(actual==inventory,'qualified_source_projection_changed')
    fence_path=CTL/'technical-queue272-fence-01/result.json';fence=small_read(fence_path)
    previous=Path(fence['predecessor']['path']);prior=small_read(previous)
    queue.need(q.record(previous)=={k:fence['predecessor'][k]for k in('bytes','sha256')},'actual_fenced_predecessor_bytes')
    for key in ('tickets_inventory','claims_inventory','process_image'):
        row=fence[key];queue.need(q.record(row['path'])=={k:row[k]for k in('bytes','sha256')},'actual_fence_input_record')
    completed={}
    for row in prior['groups']:
        if row['phase']=='complete':
            value=row['finalizer'];queue.need(q.record(value['path'])=={k:value[k]for k in('bytes','sha256')},'actual_prior_finalizer')
            completed[row['group_ordinal']]=small_read(value['path'])
    closure_path=DATA/'Reviews/technical-group271-02/technical-closure.json'
    closure=small_read(closure_path);closure_job=small_read(DATA/'Reviews/technical-group271-02/result.json')
    receipt=small_read(CTL/'technical-group271-owner-02/result.json')
    queue.need(receipt['finished']and receipt['complete']and receipt['owned_job']==closure_job and
        receipt['readback']['technical_closure']==dict(path=str(closure_path),**q.record(closure_path)),'actual_technical_closure_owner')
    state=successor.adopt(plan,prior,completed,closure,closure_job,producer=manifest['producer_source_commit'],
        prior_record=dict(path=str(previous),**q.record(previous)),fence=fence,fence_record=dict(path=str(fence_path),**q.record(fence_path)),
        closure_record=dict(path=str(closure_path),**q.record(closure_path)))
    rows=state['groups'];readers={}
    remaining=1796528843.414+14*86400-time.time()
    queue.need(remaining>0,'original_queue_observation_deadline_expired');deadline=time.monotonic()+remaining
    original_index=small_read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'))
    required_group_bytes=10*(GIB+max(small_read(SDK/r['workspace_path'])['execution_limits']['maximum_primary_bytes']for r in original_index['configurations'].values()))
    def save():atomic(out/'result.json',state)
    def command(entry,args,name,wall=3600,own=False):
        with OwnedWorker(python=sys.executable,entry=(OWN if own else SCIENCE)/entry,arguments=args,output=DATA/'Reviews'/name,
            memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=wall)as worker:job=worker.wait()
        queue.need(queue.natural(job),'metadata_command_closed:'+name);return job
    def accept(row,final_path,job):
        final=small_read(final_path);queue.reader_closed(plan,row['group_ordinal'],row['execution_node'],final,job)
        row.update(phase='complete',finalizer=dict(path=str(final_path),**q.record(final_path)),finalizer_owned_job=job)
    def observe_release(row,path):
        if 'native_transport_release'in row:return
        release=read_optional(path)
        if release is None:return
        queue.transport_released(plan,row['group_ordinal'],row['execution_node'],release)
        queue.need(release['metadata_producer_root']==manifest['producer_source_commit'],'actual_release_producer')
        for ref in [release['closed_group_record'],release['published_index_record'],*[r['transport_audit']for r in release['cases']]]:
            queue.need(q.record(ref['path'])=={k:ref[k]for k in('bytes','sha256')},'actual_release_members_unchanged')
        row.update(native_transport_release=dict(path=str(path),**q.record(path)),native_transport_release_evidence=release)
    def capacity_available():
        pool=DiskCapacity(CTL/'peer-main-primary-capacity-v1')
        with pool.transaction()as db:amount=pool.quantities(db)
        return amount['reserved_bytes']+amount['committed_bytes']+required_group_bytes<=amount['capacity_bytes']and shutil.disk_usage(DATA).free>=64*GIB+required_group_bytes
    def native_barriers_ready(node):
        if node!='AQUA3060':return True
        try:
            owners=[small_read(CTL/name)for name in ('private-peer175266-native-owner-01/result.json','interleaved195270-native-owner-02/result.json')]
        except (FileNotFoundError,json.JSONDecodeError):return False
        return successor.native_barriers_closed(node,owners)
    save()
    optional.on_denial=lambda value:atomic(out/'optional-read-denials.json',dict(models_executed=False,records=value))
    try:
        with exclusive_dispatch(CTL/'peer-main-central-queue.lock'):
            while True:
                # The actual independent249 reader is adopted, never restarted.
                for row in rows:
                    if row['phase']!='reading'or 'external_reader_owner'not in row:continue
                    owner=read_optional(Path(row['external_reader_owner']))
                    if owner is None or owner.get('finished')is not True:continue
                    try:
                        queue.need(owner['complete']is True and owner['models_executed']is False and owner['Native_repeated']is False,'external249_reader_complete')
                        accept(row,Path(row['finalizer_output'])/'result.json',owner['finalizer_owned_job'])
                    except Exception:row.update(phase='review',error=traceback.format_exc());state['failures'].append(dict(group=row['group_ordinal'],error=row['error']))
                    save()
                for row in rows:
                    if row['phase']=='reading'and 'finalizer_output'in row and 'external_reader_owner'not in row:
                        observe_release(row,Path(row['finalizer_output'])/'transport-complete.json')
                for group,worker in list(readers.items()):
                    job=worker.poll()
                    if job is None:continue
                    row=next(r for r in rows if r['group_ordinal']==group);path=Path(row['finalizer_output'])/'result.json'
                    try:accept(row,path,job)
                    except Exception:row.update(phase='review',error=traceback.format_exc(),finalizer_owned_job=job);state['failures'].append(dict(group=group,error=row['error']))
                    worker.__exit__();del readers[group];save()
                for row in rows:
                    if row['phase']not in('bootstrap','published'):continue
                    tag=queue.NODES[row['execution_node']];group=row['group_ordinal'];name=f'peer-main-b80d969b-g{group:02d}-{tag}-01'
                    closed=read_optional(DATA/'Experiments'/name/'result.json')
                    if closed is None or closed.get('finished')is not True or closed.get('all_owned_worker_jobs_closed')is not True:continue
                    external=sum(r['phase']=='reading'and 'external_reader_owner'in r for r in rows)
                    if len(readers)+external>=2 or memory()['available_physical_bytes']<5*GIB:continue
                    final=CTL/f'peer-main-queue272-g{group:02d}-finalizer-01'
                    worker=OwnedWorker(python=sys.executable,entry=OWN/'Finalize-Server15PeerMainGroupPipeline.py',
                        arguments=['--contract-directory',str(EXCHANGE/'Control'/name),'--output',str(final),'--producer-source-commit',manifest['producer_source_commit']],
                        output=DATA/'Reviews'/(final.name+'-job'),memory_bytes=3*GIB,maximum_processes=16,maximum_wall_seconds=145800)
                    readers[group]=worker;row.update(phase='reading',finalizer_output=str(final));save()
                for node,tag in queue.NODES.items():
                    available=read_optional(shared/tag/'availability.json');fresh=False
                    if available is not None:
                        fresh=(-120<=time.time()-available['utc_unix']<=120 and available['ready']is True and available['execution_node']==node and
                            available['queue_source_commit']==manifest['original_queue_source_commit']and available['runtime_fingerprint']==admission['runtime_fingerprints'][node])
                    row=queue.next_assignment(plan,rows,node,fresh and native_barriers_ready(node))
                    if row is None or time.monotonic()>deadline or not capacity_available():continue
                    group=row['group_ordinal'];name=f'peer-main-b80d969b-g{group:02d}-{tag}-01';rows.append(row);save()
                    try:
                        snapshot=out/f'g{group:02d}-availability.json';atomic(snapshot,available,new=True)
                        prepared=CTL/f'peer-main-queue272-g{group:02d}-preparation-01'
                        job=command('Prepare-Server15PeerMainDispatch.py',['--group',str(group),'--node',node,'--producer-root',queue.SCIENCE_PRODUCER,
                            '--legacy-handoff',str(CTL/'peer-main232-legacy-handoff-01/result.json'),'--output',str(prepared)],prepared.name+'-job')
                        queue.need(small_read(prepared/'result.json')['complete']is True,'prepared_group')
                        directory=EXCHANGE/'Control'/name;index=small_read(directory/'index.json');prefix=f'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/peer-main-dispatch-v1/g{group:02d}/'
                        files={prefix+name:(directory/name).read_bytes()for name in ['index.json',*[r['filename']for r in index['contracts']]]}
                        publication=gitpub.publish(GIT,Path(r'C:\Projects\nmsdk-axone-timelearner\Bin'),state['last_bin_commit'],
                            'refs/heads/work/axone_timelearner/236-main-peer-dispatch',files,out/'indices'/f'g{group:02d}.index',f'Publish the first unchanged scientific execution of main P6 group {group:02d} on {node}')
                        state['last_bin_commit']=publication['bin_commit'];row.update(publication,preparation_owned_job=job);save()
                        receipt_job=command('Read-Server15PeerMainPublication.py',['--contract-directory',str(directory),'--bin-commit',publication['bin_commit']],f'queue272-g{group:02d}-git-receipt-01',600)
                        ticket=dict(kind='axone_peer_main_queue_execution_ticket',execution_node=node,group_ordinal=group,group_name=name,condition_ids=row['condition_ids'],
                            queue_source_commit=manifest['original_queue_source_commit'],scientific_producer_root=queue.SCIENCE_PRODUCER,compiled_root_commit=p.ROOT,
                            bin_commit=publication['bin_commit'],index_record=q.record(directory/'index.json'),publication_record=q.record(directory/'publication.json'))
                        atomic(shared/tag/f'g{group:02d}.json',ticket,new=True);row.update(phase='published',receipt_owned_job=receipt_job);save()
                    except Exception:row.update(phase='review',error=traceback.format_exc());state['failures'].append(dict(group=group,error=row['error']));save()
                state['reader_jobs']={str(group):dict(finalizer_output=next(r['finalizer_output']for r in rows if r['group_ordinal']==group))for group in readers}
                save();queue.validate_rows(plan,rows)
                if queue.execution_finished(plan,rows):
                    state.update(execution_complete=True,complete=queue.finished(plan,rows),scientific_matrix_complete=queue.finished(plan,rows))
                    state['phase']='execution_queue_exhausted_full_numeric_completion_separate'
                    for tag in queue.NODES.values():atomic(shared/tag/'queue-complete.json',dict(complete=True,execution_queue_exhausted=True,scientific_matrix_complete=state['complete'],compiled_root_commit=p.ROOT),new=True)
                    break
                if not readers and all(r['phase']in('complete','review','technical_closed')for r in rows)and (len(rows)==25 or all(any(r['execution_node']==n and r['phase']=='review'for r in rows)for n in queue.NODES)):
                    state['phase']='closed_outcomes_preserved_technical_review_required';break
                if time.monotonic()>deadline and not readers and all(r['phase']in('complete','review','technical_closed')for r in rows):state['phase']='no_new_assignments_after_observation_deadline';break
                time.sleep(5)
    except Exception:state['error']=traceback.format_exc()
    finally:
        # These are auxiliary readers only; scientific groups belong to node coordinators.
        for worker in readers.values():worker.__exit__()
        state['finished']=True;save()
    return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())
