"""Seal three closed controls, debit real bytes and reuse the full nine-window reader."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,socket,sys,time,traceback,uuid
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0');ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(p,name):
    spec=importlib.util.spec_from_file_location(name,p);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive-adapter',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060' and not a.output.exists() and a.output.resolve().is_relative_to(CTL)
    a.output.mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(SDK),str(Path(__file__).parent)]
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd'+os.pathsep+os.environ.get('PATH','')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    seal=load(a.archive_adapter,'bound_control_finalizer_seal');seal.root_identity(DATA,ARCHIVE)
    pool=DiskCapacity(CTL/'bound-runtime-control-primary-capacity-v1')
    summary=dict(kind='axone_bound_runtime_control_acceptance',analysis_complete=False,finished=False,
        models_executed_by_finalizer=False,scientific_matrix_executed=False,parallel_profile_admitted=False,
        compiled_root_commit='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e',phase='waiting_for_closed_controls',nodes=[])
    def save():(a.output/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
    def sealed(folder,role):
        pointer=DATA/'Seals'/folder.name/'pointer.archive.json'
        if not pointer.exists():
            with contextlib.redirect_stdout(io.StringIO()):seal.seal(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,
                attempt=folder,seal_id=folder.name,role=role,maximum_bytes=4*1024**3,maximum_files=20000))
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,
            verify_pointer=pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        return pointer,read(pointer)
    save()
    try:
        tags=('n15','n08','n14');deadline=time.monotonic()+3600
        while True:
            ready=[]
            for tag in tags:
                path=DATA/'NativeChecks'/('bound-control-0af2f8e0-'+tag+'-01')/'result.json'
                try:
                    value=read(path)
                    mapping=read(path.parent/'archive-drive-after.json')
                except(FileNotFoundError,json.JSONDecodeError):continue
                if(value.get('complete')or value.get('error'))and type(mapping.get('released'))is bool:ready.append(tag)
            summary['terminal_native_results_observed']=ready;save()
            if len(ready)==3:break
            assert time.monotonic()<deadline,'control_observation_deadline_no_retry_authorized'
            time.sleep(10)
        summary['phase']='seal_closed_native_and_read_full_windows';save()
        for tag in tags:
            label='bound-control-0af2f8e0-'+tag+'-01';native=DATA/'NativeChecks'/label
            value=read(native/'result.json');contract=read(native/'contract.json')
            assert value['execution_node']=={'n15':'AQUA3060','n08':'MINIPC','n14':'RYZEN7-5825U'}[tag]
            pointer,proof=sealed(native,'native');ticket=read(DATA/contract['capacity_ticket']['archive_relative'])
            pool.commit_closed(ticket['token'],proof['total_bytes'],proof)
            row=dict(node=tag,native=record(pointer),native_checks_passed=value['native_checks_passed'],
                metadata_only=False,numerical_parity_accepted=False);summary['nodes'].append(row);save()
        assert all(r['native_checks_passed']for r in summary['nodes']),'physical_control_failed_preserved_no_native_replay'
        for row in summary['nodes']:
            tag=row['node'];label='bound-control-0af2f8e0-'+tag+'-01';native=DATA/'NativeChecks'/label
            value=read(native/'result.json');process=read(native/'native-gate/process/result.json');mapping=read(native/'archive-drive-after.json')
            assert process['execution']=='completed' and process['validity']=='valid' and process['returncode']==0
            assert process['all_processes_closed'] and not process['descendants_terminated'] and mapping['released']is True
            assert process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed'
            contract=read(native/'contract.json');analysis_name=label+'-analysis-01';analysis=DATA/'Experiments'/analysis_name
            assert not analysis.exists(),'existing_reader_requires_explicit_review_no_automatic_replay'
            reservation=pool.reserve(analysis_name,'bound_runtime_'+tag+'_reader',contract['producer_root_commit'],
                32*1024**2,str(uuid.uuid4()),purpose='analysis')
            entry=SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalFeedbackM4Control.py'
            arguments=['--data-root',str(DATA),'--archive-id',ARCHIVE,'--gate-pointer',str(DATA/'Seals'/label/'pointer.archive.json'),
                '--baseline-pointer',str(DATA/'Seals/local-m4-smoke-076e0260-01/pointer.archive.json'),
                '--archive-adapter',str(a.archive_adapter),'--archive-adapter-sha256',record(a.archive_adapter)['sha256'],'--output',str(analysis)]
            with OwnedWorker(python=sys.executable,entry=entry,arguments=arguments,output=DATA/'Reviews'/(analysis_name+'-job'),
                memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=1200)as worker:job=worker.wait()
            row['reader_owned_job']=job;save()
            analysis_pointer,analysis_proof=sealed(analysis,'analysis')
            pool.commit_analysis_closed(read(reservation)['token'],analysis_proof,job)
            assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
            assert job['all_processes_closed'] and not job['descendants_terminated']
            actual=read(analysis/'result.json')
            assert actual['analysis_complete'] and actual['windows']==9 and actual['samples_per_window']==30001
            assert all(pair[key]['bytewise_equal']for pair in actual['trace_pairs']for key in('trace','feedback_trace'))
            assert actual['final_delay_ticks']==[540,455,293,40] and actual['fresh_training_state']=='Exact'
            row.update(numerical_parity_accepted=True,analysis=record(analysis_pointer),
                windows=9,samples_per_window=30001,reader_result=record(analysis/'result.json'));save()
        with pool.transaction()as db:
            rows=db.execute('SELECT attempt_id,state,actual FROM allocations').fetchall()
            assert len(rows)==6 and all(r['state']=='committed'for r in rows)
            summary['capacity_accounting']={r['attempt_id']:r['actual']for r in rows}
        summary.update(analysis_complete=True,phase='three_serial_controls_accepted_parallel_profile_and_matrix_pending',
            windows=27,samples_per_window=30001,reference_manifest_sha256='688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9',
            pairwise_n15_n08_n14_byte_equality_follows_from_same_full_reference=True)
    except Exception:summary['error']=traceback.format_exc()
    summary['finished']=True;save();return 0 if summary['analysis_complete']else 1
if __name__=='__main__':raise SystemExit(main())
