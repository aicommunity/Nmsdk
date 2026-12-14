"""Read260 actual main P6 outcomes without promoting the old g00 provenance."""
import argparse,contextlib,hashlib,io,json,math,re,subprocess
from pathlib import Path,PurePosixPath
KIND='axone_completed_distributed_main_evaluation_matrix'
MAIN='b80d969ba8fdd93227673bb6a48047aa28b70c42'
TAIL='63e99adf89d52de7105113ad8878ad35d3f44142'
ORIGINAL='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
CTL=Path(r'C:\Projects\nmsdk-axone-control');SDKS=Path(r'C:\Projects\nmsdk-axone-sdks')
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SPANS=(25,50,100,200,480)
QUEUE_SOURCE='174170e8c61427766897a4c3b658dc0b8ef3a3a1'
AUTHORITY_IMPLEMENTATION='d7e6a143cdc0507bc57c9b835a68b9f55789abb8'
SCIENCE_PRODUCER='2d04f864c50668c291dc60a165a0fe94d2f7835a'
QUEUE_CONTROL='peer-main-queue272-authority-n15-01/result.json'
AUTHORITY_EVIDENCE=('peer-main-queue236-authority-n15-01/result.json',
    'queue-authority246-source-qualification-01/result.json',
    'queue-authority246-source-qualification-01/launch-fence.json')
PIPELINE_IMPLEMENTATION='23eb8c3bd86a2ba7d3d4e65f1834786e20a3d431'
PIPELINE_EVIDENCE=AUTHORITY_EVIDENCE+('peer-main-queue246-authority-n15-01/result.json',
    'qualified-science235-first-finalization-01/result.json',
    'queue-pipeline250-source-qualification-03/result.json',
    'queue-pipeline250-fence-02/result.json',
    'queue-pipeline250-g01-transport-release-03/transport-complete.json')

def need(value,reason):
    if not value:raise ValueError('distributed_main_completion_'+reason)
def read(path):return json.loads(Path(path).read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def universe():
    from main_canonical_phase import all_ids
    result=sorted(all_ids());need(len(result)==260,'original260_universe');return result
def span(case):
    found=re.fullmatch(r'axone_span(25|50|100|200|480)_[a-z0-9_]+',case or '')
    need(found is not None,'case_duration');return int(found[1])
def natural(job):
    return job.get('execution')=='completed'and job.get('validity')=='valid'and type(job.get('returncode'))is int and job['returncode']==0 and job.get('all_processes_closed')is True and job.get('descendants_terminated')is False

def recovery_authority_handoff(queue,documents,records,control=CTL):
    """Provenance only; this does not assert that the new queue is complete."""
    need(len(documents)==len(records)==3,'authority_evidence_inventory')
    expected=[Path(control)/name for name in AUTHORITY_EVIDENCE]
    for path,ref in zip(expected,records):
        need(set(ref)=={'path','bytes','sha256'}and ref['path']==str(path)and type(ref['bytes'])is int and ref['bytes']>0 and
            type(ref['sha256'])is str and re.fullmatch('[0-9a-f]{64}',ref['sha256']),'authority_evidence_reference')
    predecessor,qualification,fence=documents;old_record={k:records[0][k]for k in('bytes','sha256')}
    need(queue.get('kind')=='axone_peer_main_dynamic_queue'and queue.get('queue_source_commit')==QUEUE_SOURCE and
        queue.get('scientific_producer_root')==SCIENCE_PRODUCER and queue.get('compiled_root_commit')==MAIN and
        queue.get('authority_implementation_commit')==AUTHORITY_IMPLEMENTATION and queue.get('observer_recovery_only')is True and
        queue.get('original_failed_authority_preserved')is True and queue.get('predecessor')==records[0]and
        queue.get('training_repeated')is False and queue.get('original_g00_repeated')is False and
        queue.get('original_runtime_uncertainty_preserved')is True and queue.get('models_executed_by_authority')is False,'authority_successor_scope')
    need(predecessor.get('kind')=='axone_peer_main_dynamic_queue'and predecessor.get('finished')is True and predecessor.get('complete')is False and
        predecessor.get('queue_source_commit')==QUEUE_SOURCE and predecessor.get('scientific_producer_root')==SCIENCE_PRODUCER and
        predecessor.get('compiled_root_commit')==MAIN and predecessor.get('last_bin_commit')=='9b515db21b73d03de3cb59d4ea59e97133222918'and
        predecessor.get('training_repeated')is False and predecessor.get('original_g00_repeated')is False and
        predecessor.get('models_executed_by_authority')is False and predecessor.get('original_runtime_uncertainty_preserved')is True and
        predecessor.get('failures')==[]and predecessor.get('reader_jobs')=={}and
        type(predecessor.get('error'))is str and 'PermissionError'in predecessor['error']and 'availability.json'in predecessor['error'],'authority_original_failure_preserved')
    old_groups=predecessor['groups'];expected_cases=universe();nodes=('RYZEN7-5825U','MINIPC','AQUA3060')
    need(len(old_groups)==3,'authority_only_original_bootstrap')
    for ordinal,(row,node)in enumerate(zip(old_groups,nodes),1):
        need(row==dict(group_ordinal=ordinal,execution_node=node,condition_ids=expected_cases[ordinal*10:(ordinal+1)*10],phase='bootstrap'),'authority_same_bootstrap')
    need(qualification.get('kind')=='axone_queue_authority_recovery_source_qualification'and qualification.get('finished')is True and
        qualification.get('complete')is True and qualification.get('models_executed')is False and type(qualification.get('tests_passed'))is int and
        qualification['tests_passed']==9 and qualification.get('actual_Windows_sharing_violation_and_recovery_tested')is True and
        qualification.get('original_three_groups_preserved')is True and qualification.get('no_new_dispatch_tickets_or_node_claims')is True and
        qualification.get('compiled_source_unchanged')is True and qualification.get('producer_source_commit')==AUTHORITY_IMPLEMENTATION and
        qualification.get('original_queue_source_commit')==QUEUE_SOURCE and qualification.get('scientific_producer_root')==SCIENCE_PRODUCER and
        qualification.get('predecessor_record')==old_record and natural(qualification['test_owned_job']),'authority_actual_qualification')
    need(fence.get('kind')=='axone_queue_authority_bootstrap_fence'and fence.get('complete')is True and fence.get('models_executed')is False and
        fence.get('original_task_not_running')is True and fence.get('original_process_absent')is True and
        type(fence.get('original_task_result'))is int and fence['original_task_result']==1 and
        type(fence.get('original_task_state'))is int and fence['original_task_state']==3 and
        fence.get('predecessor_record')==old_record and fence.get('private_bin_commit')=='9b515db21b73d03de3cb59d4ea59e97133222918','authority_actual_launch_fence')

def recovery_authority_evidence(queue,control=CTL):
    paths=[Path(control)/name for name in AUTHORITY_EVIDENCE];documents=[];records=[]
    for path in paths:
        raw=path.read_bytes();documents.append(json.loads(raw));records.append(dict(path=str(path),bytes=len(raw),sha256=sha(raw)))
    recovery_authority_handoff(queue,documents,records,control);return records

def authority_handoff(queue,documents,records,control=CTL):
    """The actual 236 -> 246 -> 250 metadata chain, never numeric admission."""
    need(len(documents)==len(records)==len(PIPELINE_EVIDENCE),'pipeline_evidence_inventory')
    for name,ref in zip(PIPELINE_EVIDENCE,records):
        need(set(ref)=={'path','bytes','sha256'}and ref['path']==str(Path(control)/name)and
            type(ref['bytes'])is int and 0<ref['bytes']<=1024**2 and
            type(ref['sha256'])is str and re.fullmatch('[0-9a-f]{64}',ref['sha256']),'pipeline_evidence_reference')
    old,observer,qualification,fence,release=documents[3:]
    recovery_authority_handoff(old,documents[:3],records[:3],control)
    need(old.get('finished')is False and old.get('complete')is False and len(old.get('failures',[]))==1 and
        old['failures'][0].get('group')==1 and type(old['failures'][0].get('error'))is str and
        'peer_main_evaluation_queue_reader_owner_not_closed'in old['failures'][0]['error']and old.get('reader_jobs')=={}and
        [r['phase']for r in old['groups']]==['review','bootstrap','bootstrap'],'pipeline_original246_not_rewritten')
    for row,prior in zip(old['groups'],documents[0]['groups']):
        need(all(row[k]==prior[k]for k in('group_ordinal','execution_node','condition_ids')),'pipeline_original_groups_preserved')
    need(observer.get('kind')=='axone_first_scientific_groups_independent_reading'and observer.get('finished')is False and
        observer.get('complete')is False and observer.get('models_executed')is False and observer.get('readings')==[]and
        observer.get('pending')==[dict(group=2,node='n08'),dict(group=3,node='n15')]and len(observer.get('failures',[]))==1 and
        observer['failures'][0].get('group_ordinal')==1 and observer['failures'][0].get('owned_job',{}).get('all_processes_closed')is True,
        'pipeline_original235_failure_retained')
    need(queue.get('kind')=='axone_peer_main_dynamic_queue'and queue.get('queue_source_commit')==QUEUE_SOURCE and
        queue.get('scientific_producer_root')==SCIENCE_PRODUCER and queue.get('compiled_root_commit')==MAIN and
        queue.get('authority_implementation_commit')==PIPELINE_IMPLEMENTATION and queue.get('metadata_pipeline_recovery_only')is True and
        queue.get('original_failed_authorities_preserved')is True and queue.get('predecessor')==records[3]and
        queue.get('observer_fence')==records[6]and queue.get('full_numeric_reading_still_required_for_every_group')is True and
        queue.get('training_repeated')is False and queue.get('original_g00_repeated')is False and
        queue.get('original_runtime_uncertainty_preserved')is True and queue.get('models_executed_by_authority')is False,'pipeline_scope')
    short=lambda i:{k:records[i][k]for k in('bytes','sha256')}
    need(qualification.get('kind')=='axone_peer_main_pipeline_queue_source_qualification'and qualification.get('finished')is True and
        qualification.get('complete')is True and qualification.get('models_executed')is False and
        qualification.get('producer_source_commit')==PIPELINE_IMPLEMENTATION and type(qualification.get('source_tests_passed'))is int and
        qualification['source_tests_passed']==32 and qualification.get('actual_ten_Native_archive_and_transport_release_verified')is True and
        qualification.get('g01_transport_release_record')==short(7)and qualification.get('compiled_source_unchanged')is True and
        qualification.get('original_sources_unchanged')is True and qualification.get('source_projection_unchanged')is True and
        qualification.get('no_new_dispatch_tickets_or_node_claims')is True and
        [r.get('stage')for r in qualification.get('stages',[])]==['source_tests','actual_ten_saved_archives_and_transport']and
        all(natural(r['owned_job'])for r in qualification['stages']),'pipeline_qualified_source_and_release')
    need(fence.get('kind')=='axone_queue_pipeline_exact_observer_fence'and fence.get('finished')is True and fence.get('complete')is True and
        fence.get('models_stopped')is False and fence.get('Native_restarted')is False and fence.get('old_original_results_modified')is False and
        fence.get('producer_source_commit')==PIPELINE_IMPLEMENTATION and fence.get('no_new_execution_tickets')is True and
        fence.get('separate_g01_reader_not_touched')is True and fence.get('old_files_retained_with_original_finished_false')is True and
        fence.get('queue246_record')==short(3)and fence.get('first235_record')==short(4),'pipeline_exact_observer_fence')
    identities=[('queue246',14896,'134409946345126803'),('first235',5264,'134409772357409098')]
    need(len(fence.get('targets',[]))==2,'pipeline_exact_two_observers')
    for target,(role,pid,created)in zip(fence['targets'],identities):
        need(target.get('role')==role and type(target.get('pid'))is int and target['pid']==pid and
            target.get('identity',{}).get('creation_filetime')==created and target.get('suspended')is True and
            target.get('terminated')is True and target.get('no_worker_children_verified')is True and
            type(target.get('controlled_exit_code'))is int and target['controlled_exit_code']==9001 and
            target.get('console_closed_naturally')is True,'pipeline_controlled_exact_metadata_identity')
    need(release.get('kind')=='axone_peer_main_native_transport_release'and release.get('schema_version')==1 and
        release.get('complete')is True and release.get('models_executed')is False and release.get('compiled_root_commit')==MAIN and
        release.get('scientific_producer_root')==SCIENCE_PRODUCER and release.get('metadata_producer_root')==PIPELINE_IMPLEMENTATION and
        release.get('group_ordinal')==1 and release.get('execution_node')=='RYZEN7-5825U'and
        release.get('all_owned_native_jobs_closed')is True and release.get('full_numeric_reading_attested')is False and
        release.get('classification_attested')is False and release.get('training_repeated')is False and release.get('original_g00_repeated')is False and
        [r['case_id']for r in release.get('cases',[])]==universe()[10:20]and
        all(r.get('native_checks_passed')is True and r.get('transport_audit_complete')is True for r in release['cases']),
        'pipeline_release_is_not_numeric_completion')

def authority_evidence(queue,control=CTL):
    import technical_queue_provenance as technical
    names=list(PIPELINE_EVIDENCE)
    successor=queue.get('authority_implementation_commit')==technical.IMPLEMENTATION
    if successor:names.extend(technical.EXTRA_EVIDENCE)
    documents=[];records=[]
    for name in names:
        path=Path(name)if Path(name).is_absolute()else Path(control)/name
        need(path.stat().st_size<=1024**2,'authority_metadata_size_budget')
        raw=path.read_bytes();documents.append(json.loads(raw))
        records.append(dict(path=str(path),bytes=len(raw),sha256=sha(raw)))
    if successor:technical_authority_handoff(queue,documents,records,control)
    else:authority_handoff(queue,documents,records,control)
    return records

def technical_authority_handoff(queue,documents,records,control=CTL):
    """The real272 lineage is separate from unchanged full260 prerequisites."""
    import technical_queue_provenance as technical
    need(len(documents)==len(records)==len(PIPELINE_EVIDENCE)+len(technical.EXTRA_EVIDENCE),'technical_evidence_inventory')
    offset=len(PIPELINE_EVIDENCE)
    authority_handoff(documents[offset],documents[:offset],records[:offset],control)
    return technical.validate(queue,documents[offset:],records[offset:],control=control,
        expected_cases=universe(),queue_source=QUEUE_SOURCE,science=SCIENCE_PRODUCER,compiled=MAIN)
def member(root,name):
    need(type(name)is str and name and '\\'not in name and ':'not in name and not PurePosixPath(name).is_absolute()and all(s not in ('','..','.')for s in name.split('/')),'relative_member')
    root=Path(root).resolve(strict=True);path=root/name
    need(path.resolve(strict=True).is_relative_to(root)and not any(p.is_symlink()or p.is_junction()for p in(path,*path.parents)if p!=root.parent),'member_alias')
    return path
def pointer_ref(data,path):
    path=Path(path);value=read(path);return dict(archive_relative=path.relative_to(data).as_posix(),**record(path),manifest_sha256=value['manifest']['sha256'])
def file_ref(data,path):return dict(data_relative_path=Path(path).relative_to(data).as_posix(),**record(path))
def artifact_member(data,proof,ref):
    path=member(data,ref['data_relative_path']);folder=member(data,proof['attempt_relative'])
    need(path.is_relative_to(folder),'artifact_parent_scope')
    manifest=read(member(data,proof['manifest_relative']));stored=dict(bytes=ref['stored_bytes'],sha256=ref['stored_sha256'])
    need(manifest['files'][path.relative_to(folder).as_posix()]==stored and record(path)==stored and
        ref['encoding']in('identity','qt-qcompress-zlib-v1')and type(ref['raw_bytes'])is int and ref['raw_bytes']>0 and
        re.fullmatch('[0-9a-f]{64}',ref['raw_sha256']),'artifact_manifest_membership')
    return ref
def study_references(data,proof,case):
    folder=member(data,proof['attempt_relative'])/'native-gate/native/AxoneMainEvaluation'/case
    study=read(folder/'study.json');refs=dict(native_study=file_ref(data,folder/'study.json'));artifacts=study['artifacts']
    need(len({r['path']for r in artifacts})==len(artifacts)and study['complete']is True and study['id']==case,'actual_parent_study')
    for key,name in [('post_cal_archive','evaluation-archive.json'),('pre_test_lock','pre-test-lock.json'),('evaluation_corpus','corpus.json')]:
        selected=[r for r in artifacts if r['path']in(name,name+'.zlib')];need(len(selected)==1,'unique_parent_artifact')
        ref=dict(selected[0],data_relative_path=(folder/selected[0]['path']).relative_to(data).as_posix());ref.pop('path')
        refs[key]=artifact_member(data,proof,ref)
    return refs
def pointer(data,ref,adapter,role,full=True):
    need(set(ref)=={'archive_relative','bytes','sha256','manifest_sha256'},'pointer_shape')
    path=member(data,ref['archive_relative']);need(record(path)=={k:ref[k]for k in('bytes','sha256')},'pointer_bytes')
    value=read(path);need(value['archive_id']==ARCHIVE and value['volume_serial']=='CC129017'and value['manifest']['sha256']==ref['manifest_sha256'],'pointer_identity')
    if full:
        with contextlib.redirect_stdout(io.StringIO()):adapter.verify(argparse.Namespace(data_root=Path(data),archive_id=ARCHIVE,verify_pointer=path,maximum_bytes=64*1024**3,maximum_files=1000000))
    status=value['status']
    if role=='analysis':need(status['role']=='analysis'and status['analysis_complete']is True,'complete_analysis_pointer')
    else:
        need(status['role']=='native'and status['process_closure']=='bound_windows_job_closed','closed_native_pointer')
        if role=='accepted_native':
            evidence=status['process_evidence'];need(status['complete']is True and status['native_checks_passed']is True and status['validity']=='valid'and
                evidence['execution']=='completed'and evidence['runtime_provenance']=='loaded_files_captured'and evidence['cooperative_capture']=='completed','accepted_native_pointer')
        elif role=='original_failed_native':
            need(status['native_checks_passed']is False and status['process_evidence']['runtime_provenance']!='loaded_files_captured','original_unknown_must_remain_unknown')
        else:need(False,'pointer_role')
    return value
def source_document(source,ref):
    raw=member(source,ref['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
    need(len(raw)==ref['canonical_lf_bytes']and sha(raw)==ref['canonical_lf_sha256'],'frozen_source_document');return json.loads(raw)
def counts(value):
    need(type(value)is dict and all(type(value.get(k))is int and value[k]>=0 for k in('TP','FN','FP','TN'))and value['TP']+value['FN']==1 and value['FP']+value['TN']==256,'independent_counts')

def original_prefix(condition,partial):
    """Metadata of an already audited prefix is not an accepted full P6 run."""
    old=partial['checked_windows'];planned=condition['windows']
    need(partial['analysis_complete']is True and partial['numeric_identity_audit_complete']is True and partial['native_execution_verified']is False and
        partial['complete_test_attested']is False and partial['classification_attested']is False and partial['original_runtime_provenance_status_unchanged']is True,'original_partial_scope')
    need(condition['original_runtime_root']==ORIGINAL and condition['training_repeated']is False and condition['calibration_repeated']is False and
        condition['complete_old_windows_repeated']is False and condition['original_native_execution_verified']is False and condition['classifier_accepted']is False,'continuation_scope')
    need(condition['id']==partial['case_id']and len(old)==partial['actual_windows']==condition['completed_prefix_windows']and
        len(planned)==condition['maximum_new_presentations']and len(old)+len(planned)==283,'original_partition_counts')
    expected=[('cal'+str(i),'Characterization')for i in range(17)]+[('test'+str(i),'independent_Test')for i in range(condition['completed_test_windows'])]
    need([(r['id'],r['phase'])for r in old]==expected,'original_chronological_prefix')
    ledger=partial['derived_window_ledger'];by_id={r['id']:r for r in ledger}
    need(len(by_id)==len(ledger)==len(old)and set(by_id)=={r['id']for r in old},'original_ledger_members')
    for row in old:
        for field,artifact in [('raw_sha256','trace'),('observation_sha256','observation'),('physical_sha256','physical')]:
            digest=row[field]
            need(type(digest)is str and re.fullmatch('[0-9a-f]{64}',digest)and by_id[row['id']][artifact]['raw_sha256']==digest,'original_ledger_raw_identity')
    need([{k:r[k]for k in('id','phase','corpus_id')}for r in planned]==partial['missing_windows']and
        len({r['id']for r in [*old,*planned]})==283,'partition_original_ledgers')
    need(partial['calibration']['confirmed']is False and partial['calibration']['state']=='NoMeasuredGap'and
        partial['calibration']['threshold']==condition['threshold']==1. and condition['completed_calibration_windows']==17 and
        partial['actual_samples']==len(old)*30001,'unchanged_original_calibration')
    return dict(case_id=condition['id'],original_windows=len(old),missing_windows=len(planned),original_native_execution_verified=False,full_p6_accepted=False)

def partition(condition,partial,tail):
    """The old complete prefix and only new missing windows must cover283 once."""
    original_prefix(condition,partial);old=partial['checked_windows'];new=tail['checked_new_windows'];planned=condition['windows']
    need(tail['analysis_complete']is True and tail['new_native_execution_verified']is True and tail['original_native_execution_verified']is False and
        tail['composite_native_execution_verified']is False and tail['classifier_accepted']is False and tail['diagnostic_evaluation']is True and
        tail['sample_audit_complete']is True and tail['classification_counts_computed']is True,'tail_scope')
    need(condition['id']==partial['case_id']==tail['case_id']and len(old)==partial['actual_windows']==condition['completed_prefix_windows']and
        len(new)==len(planned)==condition['maximum_new_presentations']==tail['new_windows']and len(old)+len(new)==tail['composite_windows']==283,'exact_partition_counts')
    need([(r['id'],r['phase'])for r in new]==[(r['id'],r['phase'])for r in planned]and
        len({r['id']for r in [*old,*new]})==283,'partition_overlap_or_order')
    need(partial['actual_samples']==len(old)*30001 and tail['new_samples']==len(new)*30001 and tail['composite_samples']==283*30001,'partition_samples')
    counts(tail['independent_counts']);return dict(original_windows=len(old),new_windows=len(new),complete_windows=283,
        original_samples=partial['actual_samples'],new_samples=tail['new_samples'],complete_samples=tail['composite_samples'])

def direct_row(case,analysis,refs,group,node):
    need(analysis.get('kind')=='axone_main_evaluation_analysis'and analysis.get('analysis_complete')is True and
        analysis.get('native_execution_verified')is True and analysis.get('classification_evaluated')is True and analysis['case_id']==case,'direct_complete_reader')
    need(analysis['native_manifest_sha256']==refs['native_pointer']['manifest_sha256'],'direct_reader_bound_native')
    counts(analysis['independent_counts'])
    return dict(case_id=case,span_ms=span(case),evidence_kind='direct_main',compiled_root_commit=MAIN,group_ordinal=group,execution_node=node,
        original_native_execution_verified=True,complete_numeric_observations=True,classifier_accepted_before_test=analysis['classifier_accepted_before_test'],
        diagnostic_evaluation=analysis['diagnostic_evaluation'],source_training_complete=analysis['source_training_complete'],
        source_training_native_execution_verified=analysis['source_training_native_execution_verified'],training_parent_provenance=analysis['training_parent_provenance'],
        actual_windows=analysis['actual_windows'],actual_samples=analysis['actual_samples'],calibration=analysis['calibration'],
        independent_counts=analysis['independent_counts'],historical_counts=analysis['historical_counts'],references=refs)

def retained_row(condition,original_config,partial,tail,refs):
    quantities=partition(condition,partial,tail);binding=original_config['training_binding']
    return dict(case_id=condition['id'],span_ms=span(condition['id']),evidence_kind='retained_composite',original_root_commit=ORIGINAL,
        continuation_root_commit=TAIL,original_native_execution_verified=False,new_tail_native_execution_verified=True,
        composite_native_execution_verified=False,original_runtime_uncertainty_preserved=True,complete_numeric_observations=True,
        classifier_accepted_before_test=False,diagnostic_evaluation=True,source_training_complete=binding['training_complete'],
        source_training_native_execution_verified=binding.get('provenance_kind')!='retained_training_payload_v1',
        training_parent_provenance=binding.get('provenance_kind','direct_training_v1'),actual_windows=283,actual_samples=tail['composite_samples'],
        calibration=partial['calibration'],independent_counts=tail['independent_counts'],historical_counts=tail['historical_counts'],
        quantities=quantities,references=refs)

def inventory(value,expected=None):
    expected=universe()if expected is None else expected;old=set(expected[:10])
    need(type(expected)is list and len(expected)==260 and expected==sorted(set(expected)),'expected_case_universe')
    need(value.get('kind')==KIND and type(value.get('schema_version'))is int and value['schema_version']==1 and
        value.get('analysis_complete')is True and value.get('evaluation_matrix_complete')is True and
        value.get('models_executed_by_reader')is False and value.get('training_repeated')is False and value.get('original_g00_repeated')is False and
        value.get('complete_original_runtime_attestation')is False and value.get('original_runtime_uncertainty_preserved')is True,'catalog_scope')
    rows=value['cases'];need(len(rows)==260 and [r['case_id']for r in rows]==expected,'exact260_cases')
    groups=value['groups'];need(len(groups)==25 and [g['group_ordinal']for g in groups]==list(range(1,26))and
        all(g['all_owned_jobs_closed']is True and g['cases']==expected[g['group_ordinal']*10:(g['group_ordinal']+1)*10]for g in groups),'exact25_new_closed_groups')
    for row in rows:
        need(row['span_ms']==span(row['case_id'])and row['complete_numeric_observations']is True and
            all(type(row.get(k))is bool for k in('classifier_accepted_before_test','diagnostic_evaluation','source_training_complete','source_training_native_execution_verified'))and
            row['diagnostic_evaluation']is(not row['classifier_accepted_before_test']),'outcome_types')
        need(row['training_parent_provenance']in('direct_training_v1','physical_reconstruction_v1','retained_training_payload_v1'),'known_training_provenance')
        counts(row['independent_counts'])
        need(type(row['actual_windows'])is int and row['actual_windows']in(283,300,317)and type(row['actual_samples'])is int and
            row['actual_samples']==row['actual_windows']*30001,'all_window_samples')
        calibration=row['calibration'];need(type(calibration.get('confirmed'))is bool and type(calibration.get('threshold'))in(int,float)and
            math.isfinite(calibration['threshold'])and calibration['threshold']>0,'calibration_types')
        need(row['classifier_accepted_before_test']is(row['source_training_complete']and row['source_training_native_execution_verified']and calibration['confirmed']),'no_classifier_promotion')
        historical=row['historical_counts'];need(all(type(historical.get(k))is int and historical[k]>=0 for k in('TP','FN','FP','TN'))and sum(historical[k]for k in('TP','FN','FP','TN'))==8,'historical_counts')
        if row['case_id']in old:
            need(row['evidence_kind']=='retained_composite'and row['original_root_commit']==ORIGINAL and row['continuation_root_commit']==TAIL and
                row['original_native_execution_verified']is False and row['composite_native_execution_verified']is False and
                row['new_tail_native_execution_verified']is True and row['original_runtime_uncertainty_preserved']is True and
                row['classifier_accepted_before_test']is False and row['actual_windows']==283 and row['calibration']['confirmed']is False and
                row['calibration']['state']=='NoMeasuredGap'and row['quantities']['original_windows']+row['quantities']['new_windows']==283,'retained_unknown_not_promoted')
        else:need(row['evidence_kind']=='direct_main'and row['compiled_root_commit']==MAIN and row['original_native_execution_verified']is True and
            type(row['group_ordinal'])is int and row['group_ordinal']==expected.index(row['case_id'])//10 and
            row['execution_node']==groups[row['group_ordinal']-1]['execution_node']and row['execution_node']in('AQUA3060','MINIPC','RYZEN7-5825U'),'direct_runtime_scope')
    need(sum(r['quantities']['original_windows']for r in rows if r['evidence_kind']=='retained_composite')==2283 and
        sum(r['quantities']['new_windows']for r in rows if r['evidence_kind']=='retained_composite')==547,'retained2283_plus547')

def prerequisites(control=CTL):
    paths=[control/QUEUE_CONTROL,control/'qualified-science235-retained-first-owner-01/result.json']
    queue,retained=[read(p)for p in paths]
    need(queue.get('kind')=='axone_peer_main_dynamic_queue'and queue.get('finished')is True and queue.get('complete')is True and
        queue.get('compiled_root_commit')==MAIN and len(queue['groups'])==25 and all(r['phase']=='complete'for r in queue['groups']),'full_main_queue_not_closed')
    authority_evidence(queue,control)
    need(retained.get('kind')=='axone_retained_main_group_owner'and retained.get('finished')is True and retained.get('complete')is True and
        retained.get('all_owned_worker_jobs_closed')is True and len(retained['cases'])==10 and all(r['native_checks_passed']is True and r['reader_complete']is True and natural(r['reader_owned_job'])for r in retained['cases']),'all_ten_tail_readers_not_closed')
    return queue,retained,paths

def collect(data,adapter,control=CTL):
    """Full archive inventories once; existing independent numerical readers remain authoritative."""
    queue,retained,control_paths=prerequisites(control);data=Path(data).resolve(strict=True);adapter.root_identity(data,ARCHIVE)
    before=[record(p)for p in control_paths];authority_records=authority_evidence(queue,control);source=SDKS/MAIN[:8];tail_source=SDKS/TAIL[:8]
    original_plan=read(source/(BASE+'P6/main-matrix-26x10-v1/plan.json'));expected=[case for g in original_plan['groups']for case in g['condition_ids']]
    need(expected==universe(),'actual_original_plan')
    rows=[];groups=[]
    for group in sorted(queue['groups'],key=lambda r:r['group_ordinal']):
        ordinal=group['group_ordinal'];final_path=Path(group['finalizer']['path']);need(record(final_path)=={k:group['finalizer'][k]for k in('bytes','sha256')},'finalizer_record')
        final=read(final_path);need(final['finished']is True and final['complete']is True and final['all_owned_native_jobs_closed']is True and
            natural(group['finalizer_owned_job'])and [r['case_id']for r in final['cases']]==original_plan['groups'][ordinal]['condition_ids'],'actual_closed_group')
        groups.append(dict(group_ordinal=ordinal,execution_node=group['execution_node'],cases=[r['case_id']for r in final['cases']],all_owned_jobs_closed=True,
            finalizer=dict(path=str(final_path),**record(final_path))))
        for case in final['cases']:
            need(all(case[k]is True for k in('native_accounted','transport_audit_complete','reader_complete','native_checks_passed'))and natural(case['reader_owned_job']),'actual_completed_case')
            refs={}
            for key,role in [('native_pointer','accepted_native'),('analysis_pointer','analysis')]:
                path=member(data,case[key]['archive_relative']);need(record(path)=={k:case[key][k]for k in('bytes','sha256')},'pinned_case_pointer_changed')
                refs[key]=pointer_ref(data,path);proof=pointer(data,refs[key],adapter,role)
                if key=='analysis_pointer':analysis=read(member(data,proof['attempt_relative'])/'result.json')
                else:
                    native_proof=proof
                    native_folder=member(data,proof['attempt_relative']);actual=read(native_folder/'result.json');runtime=read(native_folder/'runtime.json')
                    need(actual['compiled_root_commit']==MAIN and actual['execution_node']==group['execution_node']and
                        runtime['source_closure']['root']['head']==MAIN and actual['selected_test_id']=='P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+case['case_id'],'direct_actual_compiled_recorder')
            audit=Path(case['transport_audit']['path']);need(record(audit)=={k:case['transport_audit'][k]for k in('bytes','sha256')}and read(audit)['complete']is True,'actual_transport_audit')
            refs['transport_audit']=dict(path=str(audit),**record(audit));refs.update(study_references(data,native_proof,case['case_id']))
            rows.append(direct_row(case['case_id'],analysis,refs,ordinal,group['execution_node']))
    index=read(tail_source/(BASE+'P6/retained-main-continuation-v1/index.json'));declarations={Path(r['workspace_path']).stem:r for r in index['configurations']}
    for case in retained['cases']:
        name=case['case_id'];condition=source_document(tail_source,declarations[name]);original=source_document(tail_source,condition['original_configuration_record']);refs={}
        for key,path,role in [('original_native_pointer',member(data,condition['original_native_pointer']['archive_relative']),'original_failed_native'),
            ('partial_analysis_pointer',member(data,condition['partial_analysis_pointer']['archive_relative']),'analysis'),
            ('tail_native_pointer',Path(case['native_pointer']),'accepted_native'),('tail_analysis_pointer',Path(case['analysis_pointer']),'analysis')]:
            refs[key]=pointer_ref(data,path);proof=pointer(data,refs[key],adapter,role)
            if key=='original_native_pointer':original_proof=proof
            if key=='partial_analysis_pointer':partial=read(member(data,proof['attempt_relative'])/'result.json')
            if key=='tail_analysis_pointer':tail=read(member(data,proof['attempt_relative'])/'result.json')
            if key=='tail_native_pointer':
                actual=read(member(data,proof['attempt_relative'])/'result.json')
                need(actual['kind']=='axone_retained_main_native_result'and actual['compiled_root_commit']==TAIL and actual['case_id']==name and
                    actual['training_executed']is False and actual['calibration_executed']is False,'tail_actual_compiled_recorder')
        need(partial['native_pointer_sha256']==refs['original_native_pointer']['sha256']and tail['source_commit']==TAIL and
            tail['native_pointer']['sha256']==refs['tail_native_pointer']['sha256']and tail['original_native_pointer']['sha256']==refs['original_native_pointer']['sha256']and
            tail['partial_pointer']['sha256']==refs['partial_analysis_pointer']['sha256'],'retained_readers_bound_to_the_same_three_parents')
        refs.update(post_cal_archive=condition['post_cal_archive'],pre_test_lock=condition['pre_test_lock'],original_configuration_record=condition['original_configuration_record'],corpus_record=condition['corpus_record'])
        for key in('post_cal_archive','pre_test_lock'):artifact_member(data,original_proof,refs[key])
        rows.append(retained_row(condition,original,partial,tail,refs))
    need(before==[record(p)for p in control_paths],'closed_controls_changed')
    need(authority_records==authority_evidence(queue,control),'authority_evidence_changed')
    value=dict(kind=KIND,schema_version=1,analysis_complete=True,evaluation_matrix_complete=True,models_executed_by_reader=False,
        training_repeated=False,original_g00_repeated=False,complete_original_runtime_attestation=False,original_runtime_uncertainty_preserved=True,
        cases=sorted(rows,key=lambda r:r['case_id']),groups=groups,control_records=[dict(path=str(p),**r)for p,r in zip(control_paths,before)],
        authority_evidence_records=authority_records)
    inventory(value,expected);return value

def reference_contract(specification):
    """Shape only: a declaration never attests a complete scientific matrix."""
    need(specification.get('kind')=='axone_distributed_main_completion_reference'and
        type(specification.get('schema_version'))is int and specification['schema_version']==1 and
        specification.get('complete_original_runtime_attestation')is False and
        specification.get('original_runtime_uncertainty_preserved')is True and
        type(specification.get('reader_producer_root'))is str and re.fullmatch('[0-9a-f]{40}',specification['reader_producer_root']),'typed_handoff_reference')
    ref=specification.get('pointer');need(type(ref)is dict and set(ref)=={'archive_relative','bytes','sha256','manifest_sha256'},'handoff_pointer_shape')
    name=ref['archive_relative']
    need(type(name)is str and name.startswith('Seals/')and name.endswith('/pointer.archive.json')and
        '\\'not in name and ':'not in name and all(s not in('','..','.')for s in name.split('/'))and
        type(ref['bytes'])is int and 0<ref['bytes']<=1024**2 and
        all(type(ref[k])is str and re.fullmatch('[0-9a-f]{64}',ref[k])for k in('sha256','manifest_sha256')),'handoff_pointer_identity')

def handoff(data,specification,output_adapter,input_adapter):
    """Recheck compact immutable references; P7 must fully verify its selected parent."""
    reference_contract(specification)
    queue,_,control_paths=prerequisites()
    proof=pointer(data,specification['pointer'],output_adapter,'analysis');value=read(member(data,proof['attempt_relative'])/'result.json');inventory(value)
    need(value['control_records']==[dict(path=str(path),**record(path))for path in control_paths],'exact_closed_authoritative_controls')
    evidence=authority_evidence(queue)
    need(value.get('authority_evidence_records')==evidence,'exact_authority_handoff_evidence')
    need(value['reader_producer_root']==specification['reader_producer_root']and
        re.fullmatch('[0-9a-f]{40}',value['reader_producer_root'])and
        Path(input_adapter.__file__).resolve(strict=True)==Path(value['input_archive_adapter']['path']).resolve(strict=True)and
        record(Path(value['input_archive_adapter']['path']))=={k:value['input_archive_adapter'][k]for k in('bytes','sha256')},'handoff_published_reader_or_input_adapter')
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    published=subprocess.check_output([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner',
        'show',value['reader_producer_root']+':Scripts/StructTrain/AxoneTimeLearner/distributed_main_completion.py'],creationflags=0x08000000)
    need(sha(published)==value['reader_canonical_lf_sha256'],'published_catalog_reader')
    for control in value['control_records']:
        path=Path(control['path']);need(path.resolve(strict=True).is_relative_to(CTL)and record(path)=={k:control[k]for k in('bytes','sha256')},'closed_control_changed')
    for row in value['cases']:
        kinds=[('native_pointer','accepted_native'),('analysis_pointer','analysis')]if row['evidence_kind']=='direct_main'else[
            ('original_native_pointer','original_failed_native'),('partial_analysis_pointer','analysis'),('tail_native_pointer','accepted_native'),('tail_analysis_pointer','analysis')]
        for key,role in kinds:pointer(data,row['references'][key],input_adapter,role,full=False)
    return dict(matrix_pointer=dict(path=str(member(data,specification['pointer']['archive_relative'])),**specification['pointer']),manifest_sha256=proof['manifest']['sha256'],cases=260,direct_native_cases=250,
        retained_composite_cases=10,complete_original_runtime_attestation=False,original_runtime_uncertainty_preserved=True,
        control_records=value['control_records'],authority_evidence_records=evidence,
        selected_parent_still_requires_full_archive_verification=True,training_repeated=False)
