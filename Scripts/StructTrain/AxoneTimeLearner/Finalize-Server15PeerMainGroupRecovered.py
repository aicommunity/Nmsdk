"""Account closed peer Native, audit transport, then run the frozen full P6 reader."""
import argparse,contextlib,importlib.util,io,json,os,re,socket,sys,traceback,uuid
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import peer_main_evaluation as p
import peer_main_publication as pub
import peer_main_transport_audit as transported
import qualified_axone_runtime as q
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
GIB=1024**3;MIB=1024**2

def reader_arguments(data,pointer,archive,output):
    # This is the actual five-option interface of the frozen b80 reader.
    # Archive identity is checked by its unchanged sealer and by this owner.
    return ['--data-root',str(data),'--gate-pointer',str(pointer),'--archive-adapter',str(archive),
        '--archive-adapter-sha256',q.sha(archive),'--output',str(output)]

def failed_cli_predecessor(path):
    p.need(Path(path).resolve(strict=True)==CTL/'qualified-science235-g01-finalizer-01/result.json','reader_recovery_exact_predecessor_path')
    old=q.read(path)
    p.need(old['kind']=='axone_peer_main_group_finalizer'and old['finished']is True and old['complete']is False and
        old['group_ordinal']==1 and old['execution_node']=='RYZEN7-5825U'and old['all_owned_native_jobs_closed']is True and len(old['cases'])==10,
        'reader_recovery_actual_failed_predecessor')
    for row in old['cases']:
        job=row['reader_owned_job'];log=DATA/'Reviews'/(row['attempt_id']+'-analysis-01-job')/'stderr.log'
        p.need(row['native_accounted']is True and row['native_checks_passed']is True and row['transport_audit_complete']is True and
            row['reader_complete']is False and job['execution']=='process_error'and job['validity']=='valid'and job['returncode']==2 and
            job['all_processes_closed']is True and job['descendants_terminated']is False and
            'error: unrecognized arguments: --archive-id'in log.read_text()and not(DATA/'Experiments'/(row['attempt_id']+'-analysis-01')).exists(),
            'reader_recovery_CLI_failed_before_analysis')
    return old
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--contract-directory',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--predecessor',type=Path,required=True);parser.add_argument('--producer-source-commit',required=True);a=parser.parse_args()
    p.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','finalizer_authority');sys.path.insert(0,str(SDK))
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import outcome_scope
    spec=importlib.util.spec_from_file_location('peer_main_finalizer_seal',Path(__file__).parent/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    seal.root_identity(DATA,pub.ARCHIVE)
    bundle=a.contract_directory.resolve(strict=True);index=q.read(bundle/'index.json');p.publication_valid(q.read(bundle/'publication.json'),index,q.record(bundle/'index.json'))
    out=a.output.resolve();p.need(out.is_relative_to(CTL)and not out.exists(),'finalizer_fresh_metadata_output');out.mkdir()
    ordinal=index['group_ordinal'];node=index['execution_node'];name=f'peer-main-b80d969b-g{ordinal:02d}-{pub.NODES[node]}-01'
    group=DATA/'Experiments'/name;closed=q.read(group/'result.json');pool=DiskCapacity(index['capacity_registry'])
    predecessor=failed_cli_predecessor(a.predecessor)
    p.need(ordinal==1 and node=='RYZEN7-5825U'and re.fullmatch('[0-9a-f]{40}',a.producer_source_commit),'reader_recovery_first_group_only')
    prior_record=q.record(a.predecessor)
    state=dict(kind='axone_peer_main_group_finalizer',finished=False,complete=False,models_executed=False,group_ordinal=ordinal,
        execution_node=node,all_owned_native_jobs_closed=False,training_repeated=False,original_g00_repeated=False,cases=[],
        metadata_reader_recovery_only=True,metadata_producer_root=a.producer_source_commit,original_cli_failure_preserved=True,
        predecessor=dict(path=str(a.predecessor),**prior_record),original_failed_analysis_reservations_preserved=True)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    def sealed(folder,role):
        pointer=DATA/'Seals'/folder.name/'pointer.archive.json'
        if not pointer.exists():
            with contextlib.redirect_stdout(io.StringIO()):seal.seal(argparse.Namespace(data_root=DATA,archive_id=pub.ARCHIVE,attempt=folder,seal_id=folder.name,role=role,maximum_bytes=32*GIB,maximum_files=30000))
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=pub.ARCHIVE,verify_pointer=pointer,maximum_bytes=32*GIB,maximum_files=30000))
        return pointer,q.read(pointer)
    save()
    try:
        before=source_closure(SDK);p.need(before['root']['head']==p.ROOT and all(v['status']==''for v in before.values()),'finalizer_frozen_source')
        p.need(closed['finished']is True and closed['all_owned_worker_jobs_closed']is True and closed['execution_node']==node and
            closed['group_ordinal']==ordinal and closed['archive_drive']['released']is True and closed['compiled_root_commit']==p.ROOT,'finalizer_closed_consolidation')
        state['all_owned_native_jobs_closed']=True;save()
        # Seal/debit every native outcome first. One failed case does not erase
        # or skip accounting of another completed case in the same group.
        for r in index['contracts']:
            contract_path=bundle/r['filename'];p.need(q.record(contract_path)=={k:r[k]for k in('bytes','sha256')},'finalizer_immutable_contract')
            contract=q.read(contract_path);native=DATA/'NativeChecks'/contract['attempt_id'];row=dict(case_id=contract['case_id'],attempt_id=contract['attempt_id'],
                native_accounted=False,transport_audit_complete=False,reader_complete=False)
            state['cases'].append(row)
            try:
                pointer,proof=sealed(native,'native');ticket=q.read(q.reference(DATA,contract['capacity_ticket']))
                row.update(native_pointer=pub.reference(DATA,pointer),native_accounted=True,capacity_commit=pub.commit_native_once(pool,ticket,proof),
                    native_checks_passed=proof['status']['native_checks_passed'])
            except Exception:row['native_accounting_error']=traceback.format_exc()
            save()
        for row,r in zip(state['cases'],index['contracts']):
            if not row['native_accounted']or row.get('native_checks_passed')is not True:continue
            contract=q.read(bundle/r['filename']);native=DATA/'NativeChecks'/row['attempt_id']
            try:
                audit=transported.audit(native,contract,SDK,closed)
                audit_path=out/(row['case_id']+'-transport.json');audit_path.write_text(json.dumps(audit,indent=2)+'\n')
                row.update(transport_audit_complete=True,transport_audit=dict(path=str(audit_path),**q.record(audit_path)));save()
                analysis_name=row['attempt_id']+'-analysis-recovery249-01';analysis=DATA/'Experiments'/analysis_name
                p.need(not analysis.exists(),'finalizer_existing_reader_requires_explicit_metadata_review')
                ticket=pool.reserve(analysis_name,row['case_id']+'_reader',contract['producer_root_commit'],64*MIB,str(uuid.uuid4()),purpose='analysis')
                # The exact frozen reader and exact frozen sealer are reused.
                # Transport-specific checks above belong to this external
                # producer, not retroactively to the compiled SDK.
                archive=SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
                args=reader_arguments(DATA,q.reference(DATA,row['native_pointer']),archive,analysis)
                with OwnedWorker(python=sys.executable,entry=SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15MainEvaluation.py',
                    arguments=args,output=DATA/'Reviews'/(analysis_name+'-job'),memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=14400)as worker:job=worker.wait()
                row['reader_owned_job']=job;save();pointer,proof=sealed(analysis,'analysis')
                row['analysis_capacity_commit']=pool.commit_analysis_closed(q.read(ticket)['token'],proof,job)
                actual=q.read(analysis/'result.json')
                p.need(job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and not job['descendants_terminated']and
                    actual['analysis_complete']is True and actual['native_execution_verified']is True and actual['case_id']==row['case_id']and
                    actual['native_manifest_sha256']==q.read(q.reference(DATA,row['native_pointer']))['manifest']['sha256'],'finalizer_full_independent_reader')
                outcome_scope(actual)
                row.update(reader_complete=True,analysis_pointer=pub.reference(DATA,pointer),actual_windows=actual['actual_windows'],actual_samples=actual['actual_samples'],
                    classifier_accepted_before_test=actual['classifier_accepted_before_test'],diagnostic_evaluation=actual['diagnostic_evaluation'],
                    independent_counts=actual['independent_counts'],historical_counts=actual['historical_counts'])
            except Exception:row['reading_error']=traceback.format_exc()
            save()
        p.need(source_closure(SDK)==before,'finalizer_source_changed')
        p.need(q.record(a.predecessor)==prior_record and q.read(a.predecessor)==predecessor,'reader_recovery_predecessor_changed')
        state.update(complete=len(state['cases'])==10 and all(r['native_accounted']and r.get('reader_complete')is True for r in state['cases']),
            phase='closed_native_and_reader_outcomes_preserved')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())
