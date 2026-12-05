"""Run ten missing tails once; seal all outcomes and read successful new traces."""
import argparse,contextlib,importlib.util,io,json,os,shutil,socket,sys,time,traceback,uuid
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_axone_runtime as q
import retained_main_runtime_contract as c
import retained_main_group_admission as admission
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');GIB=1024**3;MIB=1024**2
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')

def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract-directory',type=Path,required=True)
    p.add_argument('--published-bin-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    c.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','group_authority')
    source=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf');sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
    os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation
    from windows_group_coordinator import GroupRun
    from windows_owned_worker import OwnedWorker
    import subprocess
    bundle=a.contract_directory.resolve(strict=True);index=q.read(bundle/'index.json');c.need(index['complete']and len(index['contracts'])==10,'group_published_ten_contracts')
    spec=importlib.util.spec_from_file_location('retained_group_sealer',Path(__file__).parent/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    context=None;values=[];cache=Path(r'C:\Projects\nmsdk-axone-timelearner');configscope='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/retained-main-tails-v1/'
    for row in index['contracts']:
        path=bundle/row['filename'];c.need(q.record(path)=={k:row[k]for k in('bytes','sha256')},'group_immutable_contract')
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cache/'Bin'),
            'show',a.published_bin_commit+':'+configscope+row['filename']],creationflags=0x08000000)
        c.need(published==path.read_bytes(),'group_configuration_git_publication_required')
        value=q.read(path);values.append((path,value))
        if context is None:context=q.load('retained_main','AQUA3060',DATA,value['metadata_pointer'])
        c.need(value['runtime_fingerprint']==context['runtime']['runtime_fingerprint'],'group_runtime_fingerprint')
        q.reference(DATA,value['primary_claim']);q.reference(DATA,value['capacity_ticket'])
        for r in value['external_data_inputs'].values():q.reference(DATA,r)
    q.numerical_admission(context,DATA,index['numerical_admission_pointer'],seal)
    pool=DiskCapacity(index['capacity_registry']);out=a.output.resolve();c.need(out.is_relative_to(CTL)and not out.exists(),'group_fresh_owner');out.mkdir()
    evidence=DATA/'Experiments/retained-main-tails-63e99adf-01';c.need(not evidence.exists(),'group_no_restart');evidence.mkdir()
    before=source_closure(source);state=dict(kind='axone_retained_main_group_owner',finished=False,complete=False,models_executed=None,
        original_native_execution_verified=False,original_runtime_uncertainty_preserved=True,training_repeated=False,
        calibration_repeated=False,all_owned_worker_jobs_closed=False,maximum_native_workers=10,maximum_reader_workers=4,cases=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    def sealed(folder,role):
        pointer=DATA/'Seals'/folder.name/'pointer.archive.json'
        if not pointer.exists():
            with contextlib.redirect_stdout(io.StringIO()):seal.seal(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                attempt=folder,seal_id=folder.name,role=role,maximum_bytes=32*GIB,maximum_files=30000))
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=32*GIB,maximum_files=30000))
        return pointer,q.read(pointer)
    save();reservation=None;group=None
    try:
        reservation=GroupReservation.create(CTL/'retained-main-tails-63e99adf-group-01',CTL/'local-evaluation-admission-worker.lock',
            disk_capacity_bytes=128*MIB,memory_capacity_bytes=13*GIB,coordinator_memory_bytes=512*MIB,
            minimum_free_memory_bytes=4*GIB,minimum_free_disk_bytes=64*GIB,maximum_workers=10,local_control_root=CTL)
        deadline=time.monotonic()+12*3600
        while True:
            try:reservation.__enter__();break
            except OSError:c.need(time.monotonic()<deadline,'group_host_slot_wait_limit');time.sleep(5)
        workers=[];specifications={}
        for i,(path,v)in enumerate(values):
            limits=v['execution_limits'];runtime=context['base'].parent/v['attempt_id'];native=DATA/'NativeChecks'/v['attempt_id']
            c.need(not native.exists()and not runtime.exists(),'group_never_started_tail')
            pool.admit(q.reference(DATA,v['capacity_ticket']),case_id=v['case_id'],root_commit=v['producer_root_commit'],
                storage_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',minimum_bytes=limits['maximum_primary_bytes']+GIB)
            manifest=evidence/('runtime-'+str(i).zfill(3)+'.json');write(manifest,q.copy_runtime(context,runtime,GIT))
            workers.append(dict(case_id=v['case_id'],python=sys.executable,entry=str(Path(__file__).parent/'Run-AxoneRetainedMainWorker.py'),
                arguments=['--contract',str(path),'--runtime-manifest',str(manifest),'--native-group-ticket','../native-'+str(i)+'.json'],
                memory_bytes=1280*MIB,maximum_processes=8,maximum_wall_seconds=limits['maximum_wall_seconds']+600))
            specifications[v['case_id']]=dict(source_root=str(source),source_root_commit=c.ROOT,data_root=str(DATA),archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                runtime=str(runtime),protocol=str(source/admission.INDEX),test_id=v['expected_test_ids'][0],output=str(native),
                memory_bytes=limits['maximum_memory_bytes'],wall_seconds=limits['maximum_wall_seconds'])
        state['phase']='first_ten_missing_tails';save()
        with GroupRun(reservation,workers,128*MIB,before_workers=lambda r,m:admission.prepare_tickets(r,m,specifications))as group:report=group.wait()
        state.update(group_result=report,all_owned_worker_jobs_closed=report['all_owned_worker_jobs_closed']);save()
        c.need(state['all_owned_worker_jobs_closed']is True,'group_unknown_closure')
        reservation.__exit__();reservation=None
        # Account and preserve every terminal Native, including valid failures,
        # before admitting any reader. Never restart a failed model.
        for path,v in values:
            native=DATA/'NativeChecks'/v['attempt_id'];pointer,proof=sealed(native,'native')
            pool.commit_closed(q.read(q.reference(DATA,v['capacity_ticket']))['token'],proof['total_bytes'],proof)
            actual=q.read(native/'result.json');state['cases'].append(dict(case_id=v['case_id'],attempt_id=v['attempt_id'],
                native_pointer=str(pointer),native_checks_passed=actual['native_checks_passed'],reader_complete=False));save()
        pending=[r for r in state['cases']if r['native_checks_passed']is True];active={}
        while pending or active:
            while pending and len(active)<4:
                row=pending.pop(0);name=row['attempt_id']+'-analysis-01';analysis=DATA/'Experiments'/name
                c.need(not analysis.exists(),'group_reader_existing_attempt_requires_review')
                v=next(v for _,v in values if v['case_id']==row['case_id'])
                ticket=pool.reserve(name,row['case_id']+'_reader',v['producer_root_commit'],32*MIB,str(uuid.uuid4()),purpose='analysis')
                worker=OwnedWorker(python=sys.executable,entry=Path(__file__).parent/'Analyze-Server15RetainedMainContinuation.py',
                    arguments=['--native-pointer',row['native_pointer'],'--archive-adapter',str(Path(__file__).parent/'Seal-Server15Attempt.py'),
                        '--archive-adapter-sha256',q.sha(Path(__file__).parent/'Seal-Server15Attempt.py'),'--output',str(analysis)],
                    output=DATA/'Reviews'/(name+'-job'),memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=7200)
                active[name]=(row,worker,ticket,analysis)
            for name,(row,worker,ticket,analysis)in list(active.items()):
                job=worker.poll()
                if job is None:continue
                row['reader_owned_job']=job;pointer,proof=sealed(analysis,'analysis')
                pool.commit_analysis_closed(q.read(ticket)['token'],proof,job);actual=q.read(analysis/'result.json')
                row.update(analysis_pointer=str(pointer),reader_complete=actual['analysis_complete']is True and job['returncode']==0 and
                    job['execution']=='completed'and not job['descendants_terminated']);del active[name];save()
            if active:time.sleep(.25)
        c.need(source_closure(source)==before and inventory(context['base'])==context['files'],'group_inputs_changed')
        state.update(complete=all(r['native_checks_passed']and r['reader_complete']for r in state['cases']),phase='all_closed_and_accounted')
    except Exception:
        state['error']=traceback.format_exc()
        if group is not None and group.finished:state.update(group_result=group.result,all_owned_worker_jobs_closed=group.result['all_owned_worker_jobs_closed'])
    finally:
        # Only this coordinator's owned readers may still exist after a reader
        # publication failure. Close them explicitly; preserve their outputs.
        for _,worker,_,_ in list(locals().get('active',{}).values()):
            if not worker.finished:worker.cancel()
        if reservation is not None:reservation.__exit__()
    state['finished']=True;save();return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())
