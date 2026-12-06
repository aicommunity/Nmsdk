"""Read closed archives and capacity records; do not dispatch or replay a model."""
import ast,contextlib,copy,hashlib,importlib,importlib.util,io,json,os,socket,subprocess,sys,traceback,unittest
from pathlib import Path
from types import SimpleNamespace
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
LEGACY=C/'queue-pipeline250-source-qualification-03/source';OWN=C/'technical-group271-source-01'
OUT=C/'technical-group271-owner-01';REVIEW=DATA/'Reviews/technical-group271-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(path.read_bytes())

def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)

def ref(path):return dict(path=str(path),**record(path))
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def git(repository,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),*args],creationflags=0x08000000)

def inventory(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}

def worker():
    state=dict(kind='axone_closed_technical_group_readback',finished=False,complete=False,models_executed=False,
        scientific_calculations_repeated=False,queue_modified=False,dispatch_tickets_created=False,archives_verified=0)
    def update():save(REVIEW/'verification.json',state)
    update()
    try:
        manifest=read(OWN/'source.json')
        for package,repository in ((manifest['pack'],CACHE),(manifest['bin_pack'],CACHE/'Bin')):
            pack=C/package['name'];assert record(pack)=={k:package[k]for k in('bytes','sha256')}
            with pack.open('rb')as stream:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0,done.stderr.decode(errors='replace')
        assert Path(__file__).read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',manifest['root_commit']+':'+manifest['entry_workspace_path'])
        source=OWN/'source';assert not source.exists();source.mkdir()
        for row in manifest['files']:
            raw=git(CACHE,'show',manifest['root_commit']+':'+row['workspace_path']);ast.parse(raw,filename=row['workspace_path'])
            path=source/Path(row['workspace_path']).name;path.write_bytes(raw)
            assert record(path)=={k:row[k]for k in('bytes','sha256')}
        recipe=read(OWN/'protocol.json')
        assert record(OWN/'protocol.json')==manifest['protocol_record']
        assert (OWN/'protocol.json').read_bytes().replace(b'\r\n',b'\n')==git(CACHE/'Bin','show',manifest['bin_commit']+':'+manifest['protocol_workspace_path'])
        assert recipe['kind']=='axone_closed_technical_group_protocol'and recipe['models_executed']is False and recipe['runtime_execution_allowed']is False
        assert recipe['group_ordinal']==6 and recipe['execution_node']=='AQUA3060'and recipe['maximum_wall_seconds']==5400 and recipe['maximum_memory_bytes']==2*1024**3
        old=inventory(LEGACY);assert old==read(LEGACY.parent/'source-files.json')
        sys.path[:0]=[str(source),str(LEGACY),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
        import peer_main_pipeline_queue as queue
        import peer_main_technical_closure as technical
        import peer_main_publication as publication
        import peer_main_evaluation as p
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        before=source_closure(SDK);assert before['root']['head']==p.ROOT and all(v['status']==''for v in before.values())
        suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name)for name in
            ('test_peer_main_pipeline_queue','test_peer_main_technical_closure'))
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        checks=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        save(REVIEW/'tests.json',checks);state['source_checks']=checks;update()
        assert result.wasSuccessful()and result.testsRun==recipe['source_tests_required']==34 and not result.skipped
        plan_path=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\plan.json');plan=read(plan_path)
        assert plan==queue.declaration(read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json')))
        assert recipe['compiled_root_commit']==p.ROOT and recipe['scientific_producer_root']==queue.SCIENCE_PRODUCER
        assert recipe['condition_ids']==plan['groups'][5]['condition_ids']
        bundle=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-b80d969b-g06-n15-01')
        index=read(bundle/'index.json');published=read(bundle/'publication.json')
        p.publication_valid(published,index,record(bundle/'index.json'))
        assert index['group_ordinal']==6 and index['execution_node']=='AQUA3060'
        group_path=DATA/'Experiments/peer-main-b80d969b-g06-n15-01/result.json';group=read(group_path)
        final_path=C/'peer-main-queue250-g06-finalizer-01/result.json';final=read(final_path)
        final_job_path=DATA/'Reviews/peer-main-queue250-g06-finalizer-01-job/result.json';final_job=read(final_job_path)
        assert group['finished']and group['all_owned_worker_jobs_closed']and group['group_result']['all_owned_worker_jobs_closed']
        assert group['complete']is False and group['compiled_root_commit']==p.ROOT and group['group_ordinal']==6 and group['execution_node']=='AQUA3060'and group['archive_drive']['released']
        assert final['finished']and final['complete']is False and final['all_owned_native_jobs_closed']and final['group_ordinal']==6 and final['execution_node']=='AQUA3060'
        assert final['models_executed']is False and final['training_repeated']is False and final['original_g00_repeated']is False
        assert technical.closed(final_job)and final_job['returncode']!=0
        qualification_path=LEGACY.parent/'result.json';qualification=read(qualification_path)
        assert qualification['finished']and qualification['complete']and qualification['producer_source_commit']=='23eb8c3bd86a2ba7d3d4e65f1834786e20a3d431'
        assert final['metadata_producer_root']==qualification['producer_source_commit']
        evidence={name:ref(path)for name,path in dict(closed_group=group_path,failed_finalizer=final_path,
            failed_finalizer_job=final_job_path,published_index=bundle/'index.json',publication=bundle/'publication.json',
            source_qualification=qualification_path,protocol=OWN/'protocol.json',source_manifest=OWN/'source.json',frozen_plan=plan_path).items()}
        seal_spec=importlib.util.spec_from_file_location('technical271_frozen_sealer',SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        seal=importlib.util.module_from_spec(seal_spec);seal_spec.loader.exec_module(seal)
        seal.root_identity(DATA,publication.ARCHIVE)
        pool=DiskCapacity(index['capacity_registry']);assert pool.capability['storage_id']==publication.ARCHIVE and pool.capability['volume_serial']=='CC129017'
        assert [r['case_id']for r in final['cases']]==recipe['condition_ids']
        cases=[]
        for contract_row,old_row in zip(index['contracts'],final['cases']):
            contract_path=bundle/contract_row['filename'];assert record(contract_path)=={k:contract_row[k]for k in('bytes','sha256')}
            contract=read(contract_path);case=contract['case_id'];attempt=contract['attempt_id'];assert case==old_row['case_id']and attempt==old_row['attempt_id']
            native=DATA/'NativeChecks'/attempt;pointer=DATA/'Seals'/attempt/'pointer.archive.json'
            with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,archive_id=publication.ARCHIVE,
                verify_pointer=pointer,maximum_bytes=32*1024**3,maximum_files=30000))
            proof=read(pointer);actual_path=native/'result.json';actual=read(actual_path)
            inner_path=native/'native-gate/process/result.json';inner=read(inner_path);outer=group['group_result']['workers'][case]
            assert technical.closed(inner)and technical.closed(outer)
            assert proof['attempt_relative']=='NativeChecks/'+attempt and proof['status']['role']=='native'and proof['status']['process_closure']=='bound_windows_job_closed'
            assert publication.reference(DATA,pointer)==old_row['native_pointer']and old_row['native_accounted']is True
            assert type(actual['native_checks_passed'])is bool and actual['native_checks_passed']==proof['status']['native_checks_passed']==old_row['native_checks_passed']
            assert actual['compiled_root_commit']==p.ROOT and actual['selected_test_id']=='P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+case
            ticket_path=DATA/contract['capacity_ticket']['archive_relative'];ticket=read(ticket_path)
            assert record(ticket_path)=={k:contract['capacity_ticket'][k]for k in('bytes','sha256')}
            with pool.transaction()as db:
                allocated=db.execute('SELECT * FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
                assert allocated is not None and allocated['state']=='committed'and allocated['attempt_id']==attempt
                assert allocated['actual']==proof['total_bytes']and json.loads(allocated['closure_record'])==proof
                assert Path(allocated['ticket_path']).resolve()==ticket_path.resolve()and json.loads(allocated['ticket_record'])==record(ticket_path)
                settlement=dict(state=allocated['state'],actual_bytes=allocated['actual'],requested_bytes=allocated['requested'])
            row=dict(case_id=case,attempt_id=attempt,native_checks_passed=actual['native_checks_passed'],native_accounted=True,
                transport_audit_complete=old_row['transport_audit_complete'],reader_complete=old_row['reader_complete'],
                inner_job=inner,outer_job=outer,native_pointer=ref(pointer),native_manifest_sha256=proof['manifest']['sha256'],
                native_result=ref(actual_path),inner_job_record=ref(inner_path),outer_job_record=ref(group_path),
                capacity_ticket=ref(ticket_path),capacity_settlement=settlement,
                retained_data_completeness='not_attested_by_this_receipt',
                loaded_native_files_capture='present_in_original_process_result'if inner.get('runtime_provenance')=='loaded_files_captured'and inner.get('cooperative_capture')=='completed'else'absent_in_original_process_result')
            if 'reader_owned_job'in old_row:row.update(reader_owned_job=old_row['reader_owned_job'],reader_state='closed_complete'if old_row['reader_complete']else'closed_failed')
            else:row['reader_state']='not_started'
            cases.append(row);state.update(archives_verified=len(cases),last_verified_case=case);update()
        closure=dict(kind=technical.KIND,schema_version=1,finished=True,complete=True,execution_accounted=True,
            group_ordinal=6,execution_node='AQUA3060',compiled_root_commit=p.ROOT,scientific_producer_root=queue.SCIENCE_PRODUCER,
            metadata_producer_root=manifest['root_commit'],all_owned_native_jobs_closed=True,all_finalizer_reader_jobs_closed=True,
            models_executed=False,training_repeated=False,native_retried=False,original_g00_repeated=False,native_checks_attested=False,
            full_numeric_reading_attested=False,classification_attested=False,scientific_matrix_complete=False,
            failed_finalizer_owned_job=final_job,evidence=evidence,cases=cases)
        technical.validate(closure,plan,6,'AQUA3060')
        for r in evidence.values():assert record(r['path'])=={k:r[k]for k in('bytes','sha256')}
        assert inventory(LEGACY)==old and source_closure(SDK)==before
        for r in manifest['files']:assert record(source/Path(r['workspace_path']).name)=={k:r[k]for k in('bytes','sha256')}
        save(REVIEW/'technical-closure.json',closure)
        state.update(complete=True,technical_closure=ref(REVIEW/'technical-closure.json'),compiled_source_unchanged=True,
            legacy_authority_sources_unchanged=True,capacity_registry_modified=False,scientific_completion_attested=False,
            phase='receipt_ready_authority_handoff_not_performed')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1

def main():
    config=read(OWN/'source.json');assert record(Path(__file__))==config['entry_record']
    assert not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_technical_group271_readback_owner',finished=False,complete=False,models_executed=False,queue_modified=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,
            memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=5400)as owned:job=owned.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['readback']=proof
        assert natural(job)and proof['finished']and proof['complete']
        state.update(complete=True,phase='technical_receipt_ready_queue_handoff_not_performed')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1

if __name__=='__main__':
    assert sys.argv[1:]in ([],['--worker'])
    raise SystemExit(worker()if sys.argv[1:]else main())
