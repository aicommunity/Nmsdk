"""Finite Cal of one retained condition, on admitted Elder/Jump12/Worker4.

No Test and no new Train. The first pilot Cal remains authoritative and must
not be repeated merely to adopt this general worker or new lookup sidecars.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import time
import traceback

BASE=Path('/home/user/dendr-timelearner2')
HOST=Path('/home/user/timelearner-refactor')
PRIMARY=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB=1024**3


def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')


def run(controls, *, preflight=False):
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert q['kind']=='dendr_timelearner2_condition_Cal' and q['schema_version']==1
    if q.get('preflight_only',False):assert preflight is True
    assert q['worker_host'] in ('Elder','Jump12','Worker4','M40')
    worker4=q['worker_host']=='Worker4';elder=q['worker_host']=='Elder'
    m40=q['worker_host']=='M40';local_restore=q.get('executor_local_restoration',False)
    if m40:assert local_restore is True
    BASE=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    HOST=Path('/media/user/Data/TimeLearnerRefactor') if m40 else (Path('/home/user/Nmsdk-experiments') if worker4 else Path('/home/user/timelearner-refactor'))
    assert controls.parent==BASE/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    unit=q['unit']+('-preflight' if preflight else '')
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+unit+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=BASE/'sdk'/('elder-console-20261207-a1' if elder else 'historical-python-support-20261207-a1')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    import Scripts.StructTrain.TimeLearner as package_namespace
    for name in ('contained_process','contained_runner'):
        path=controls/(name+'.py');assert hashlib.sha256(path.read_bytes()).hexdigest()==q['files'][path.name]
        full='Scripts.StructTrain.TimeLearner.'+name
        spec=importlib.util.spec_from_file_location(full,path);module=importlib.util.module_from_spec(spec)
        sys.modules[full]=module;spec.loader.exec_module(module);setattr(package_namespace,name,module)
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,applied_loader_environment
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import inspect,resource_usage
    from Scripts.StructTrain.TimeLearner.operational_diagnostics import permits_positive_audit
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _artifact_records
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    for name in ('dendr_evaluation','dendr_closed_publication'):
        path=controls/(name+'.py');assert hashlib.sha256(path.read_bytes()).hexdigest()==q['files'][path.name]
        spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.'+name,path)
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    evaluation=sys.modules['Scripts.StructTrain.TimeLearner.dendr_evaluation']
    publication=sys.modules['Scripts.StructTrain.TimeLearner.dendr_closed_publication']
    context=ArchiveContext(PRIMARY,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');context.checked()
    for filename,sha in q['files'].items():require(file_record(controls/filename)['sha256']==sha,'Cal_input_changed:'+filename)
    runtime_id={'Elder':'elder-console-20261207-a1','Jump12':'jump12-console-reuse-20261207-a1',
        'Worker4':'worker4-console-reuse-20261210-a1','M40':'m40-console-reuse-20261210-a1'}[q['worker_host']]
    runtime_path=BASE/'readbacks'/runtime_id/'NeuroModelerConsole-runtime.json'
    runtime=load(runtime_path);before=source_closure(sdk)
    require(before==runtime['source_closure'],'Cal_source_runtime_mismatch');verify_runtime(runtime)
    tests=load(resolve(q['contract_admission'],context))
    require(tests['validity']=='valid' and
        tests['tests']==7 and tests['failures']==tests['errors']==tests['skipped']==0,'Cal_prerequisites_not_admitted')
    if not elder:
        admission=load(resolve(q['runtime_admission'],context))
        require(admission['validity']=='valid' and admission['runtime_fingerprint']==runtime['runtime_fingerprint'] and
            admission['actual_loaded_files_and_whole_group_checked'],'Cal_relocated_runtime_not_admitted')
    closed=load(resolve(q['primary_terminal'],context));previous=load(resolve(q['primary_result'],context))
    require(closed['execution']=='completed' and closed['validity']=='valid' and previous['full_source_join_verified'] and
        previous['calibration_or_test_executed'] is False and previous['frequency_decision_before_cal_or_test'] and
        closed['condition_id']==previous['condition_id']==q['condition_id'] and
        closed['frequency_hz']==previous['frequency_hz'] and previous['scientific_trains']==1,
        'Cal_wrong_actual_training_condition')
    condition=load(controls/'condition.json');corpus=load(controls/'corpus.json');frequency=corpus['frequency_hz']
    compact_admission=None;cas_module=None
    phased_cas=q.get('phase_scoped_cas_reservation',False)
    require(type(phased_cas) is bool,'Cal_cas_scope_boolean')
    if phased_cas:
        full='Scripts.StructTrain.TimeLearner.dendr_cas_publication'
        spec=importlib.util.spec_from_file_location(full,controls/'dendr_cas_publication.py')
        cas_module=importlib.util.module_from_spec(spec);sys.modules[full]=cas_module;spec.loader.exec_module(cas_module)
    if q.get('compact_calibration',False):
        require(worker4,'compact_Cal_worker_required')
        full='Scripts.StructTrain.TimeLearner.dendr_compact_calibration'
        spec=importlib.util.spec_from_file_location(full,controls/'dendr_compact_calibration.py')
        module=importlib.util.module_from_spec(spec);sys.modules[full]=module;spec.loader.exec_module(module)
        compact_admission=module.admission(context,previous)
        require(compact_admission==q['compact_calibration_admission'],'compact_Cal_admission_changed')
    prefix=sdk/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2'
    require(condition['id']==q['condition_id'] and condition==load(prefix/'method-matrix-source-v1'/(condition['id']+'.json')) and
        corpus==load(prefix/'measured-corpus-v1'/('span'+str(condition['nominal_span_ms'])+'-f'+str(frequency)+'.json')) and
        frequency==previous['frequency_hz'],'Cal_condition_or_pinned_corpus_changed')
    index=load(resolve(closed['publication']['references']['bundle/bundle.json'],context))
    require(index['members']['controller/result.json']==dict(bytes=q['primary_result']['bytes'],sha256=q['primary_result']['sha256']) and
        index['members'][q['source_member']]==dict(bytes=q['physical_model']['bytes'],sha256=q['physical_model']['sha256']),
        'Cal_training_source_index_join')
    def read_source():
        source=load(resolve(q['physical_model'],context));audit_physical_model_data(source)
        require(source['model_revision']==previous['actual_model_revision'] and source['schema_version']==4 and
            source['configuration']['model']['frequency_hz']==frequency and
            source['configuration']['model']['initial_isi']==corpus['patterns'][0]['isi_s'],'Cal_wrong_actual_terminal_graph')
        return source
    decision=load(resolve(q['frequency_decision'],context))
    require(decision['training_result']==q['primary_result'] and decision['training_terminal']==q['primary_terminal'] and
        decision['schema_version']==1 and decision['kind']=='dendr_timelearner2_frequency_decision_lock' and
        decision['condition_id']==q['condition_id'] and decision['frequency_hz']==frequency and
        decision['control_20000_required']==previous['frequency_control_20000_eligible'] and
        decision['Cal_or_Test_used'] is False,
        'Cal_frequency_decision_not_locked_before_measurement')
    evaluation.phase_patterns(corpus,'characterisation')
    if preflight:
        registry=Reservations.open_existing(HOST/'resource-reservations.sqlite3')
        output=BASE/'readbacks'/(q['job_id']+'-preflight');require(not output.exists(),'Cal_preflight_new_attempt_required')
        output.mkdir();lease=registry.reserve('dtl2-'+q['job_id']+'-preflight',
            [dict(path=str(p),access=a) for p,a in ((controls,'read'),(sdk,'read'),(output,'write'))],
            ttl_seconds=600,demands=dict(slots=1,memory_bytes=GIB,disk_bytes=64*1024**2))
        try:
            read_source()
            write(output/'terminal.json',dict(kind='dendr_timelearner2_condition_Cal_preflight',schema_version=1,
                execution='completed',validity='valid',condition_id=q['condition_id'],frequency_hz=frequency,
                source_graph_index_join_verified=True,frequency_decision_locked=True,native_model_calls=0,
                physical_windows=0,scientific_trains=0,scientific_verdict=None))
        finally:registry.release(lease['token'],note='Cal input preflight completed; no model calls')
        return
    output=BASE/'readbacks'/q['job_id'];require(not output.exists(),'Cal_new_attempt_required')
    local_floor=(64 if m40 else (32 if q['worker_host']=='Jump12' else 16))*GIB
    source_limit=(1 if frequency==2000 else 4)*GIB
    local_reserve=source_limit*(4 if local_restore else 2)+128*1024**2
    primary_reserve=(GIB if m40 else source_limit+16*1024**2) if local_restore else source_limit*3+128*1024**2
    native_memory=(6 if worker4 else 8)*GIB;total_memory=native_memory+4*GIB
    if compact_admission:
        native_memory=compact_admission['native_memory_bytes'];total_memory=compact_admission['worker_memory_bytes']
    available=int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')))*1024
    require(available>=total_memory+GIB and shutil.disk_usage(BASE).free>=local_floor+local_reserve and
        shutil.disk_usage(PRIMARY).free>=64*GIB+primary_reserve,'Cal_memory_or_disk_admission')
    output.mkdir();work=output/'source';work.mkdir();cases=work/'cases';cases.mkdir()
    main=Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3')
    lease=disk=cas_scope=None;directories=[];resources=[];begun=time.monotonic();last=[0.];windows=[0];native_seconds=[0.]
    def monitor(state=None):
        if time.monotonic()-last[0]<10:return
        require(shutil.disk_usage(BASE).free>=local_floor and shutil.disk_usage(PRIMARY).free>=64*GIB,'Cal_disk_floor')
        require(sum(p.stat().st_size for p in work.rglob('*') if p.is_file() and not p.is_symlink())<=source_limit,'Cal_declared_primary_ceiling')
        if lease:main.heartbeat(lease['token'],ttl_seconds=25200)
        if disk:volume.heartbeat(disk['token'],ttl_seconds=25200)
        last[0]=time.monotonic()
    def native(name,job,operation):
        remaining=21600-(time.monotonic()-begun);require(remaining>=1,'Cal_evaluation_wall_budget_exhausted')
        case=cases/name;case.mkdir();job_path=case/'job.json';write(job_path,job);directories.append(case)
        with applied_loader_environment(runtime):
            process=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-'+operation,
                str(job_path),'--timelearner-output',str(case/'native')],Path(runtime['executable']['path']).parent,
                case/'process',maximum_wall_seconds=min(remaining,900 if operation=='physical-model-export' else remaining),
                memory_bytes=native_memory,tasks=128,cooperative_capture=True,monitor=monitor,resource_usage=True)
        require(process['execution']=='completed' and process['all_processes_closed'] and
            process['ownership_scope']=='bound_cgroup' and process['runtime_provenance']=='loaded_files_captured' and
            permits_positive_audit(case/'process',process.get('operational_diagnostics')),'Cal_native_process_not_verified')
        usage=resource_usage(case/'process/contained');write(case/'resources.json',usage)
        resources.append(dict(phase=name,wall_seconds=process['wall_seconds'],usage=usage))
        native_seconds[0]+=process['wall_seconds'];return case
    def edit(name,model,threshold=None):
        job=dict(kind='timelearner_native_physical_model_conversion_job' if threshold is None else
            'timelearner_native_physical_threshold_candidate_job',schema_version=1,
            implementation_id=model['implementation_id'],source_model_data=model)
        if threshold is None:job.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
        else:job['threshold']=threshold
        job['sha256']=digest(job);case=native(name,job,'physical-model-export')
        execution=load(case/'native/execution.json');result=load(case/'native/model.json')
        require(execution['sha256']==digest({k:v for k,v in execution.items() if k!='sha256'}) and
            execution['kind']==('timelearner_native_physical_model_conversion_execution' if threshold is None else
                'timelearner_native_physical_threshold_candidate_execution') and execution['execution']=='completed' and
            execution['job_sha256']==job['sha256'] and execution['physical_roundtrip_verified'] and
            execution['model_sha256']==result['sha256'] and execution['source_model_data_sha256']==model['sha256'] and
            not execution['source_evidence_included'] and not execution['training_certificate_transferred'] and
            not execution['controller_checkpoint_created'] and not execution['calibration_confirmed'] and
            _artifact_records(case/'native',execution)=={'model.json','input-projection.json'},'Cal_physical_edit_not_verified')
        projection=load(case/'native/input-projection.json')
        require(projection['sha256']==digest({k:v for k,v in projection.items() if k!='sha256'}) and
            projection['job_sha256']==job['sha256'] and result['source_boundary']==source['source_boundary'] and
            result['source_solo_revision']==source['model_revision'],'Cal_edit_source_join')
        audit_physical_model_data(result,frozen=True);return result,case/'native/model.json'
    def measure(phase,model):
        job=evaluation.make_job(model,corpus,phase,q['job_id']+'/'+phase)
        require(windows[0]+len(job['trials'])<=51,'Cal_physical_budget_exceeded')
        # Reserve the declared windows before launching, preserving partial attempts.
        windows[0]+=len(job['trials']);case=native(phase,job,'physical-model-evaluate')
        result=evaluation.audit_batch(case/'native',job,corpus,phase)
        write(case/'independent-evaluation.json',result);return result,case,job
    try:
        lease=main.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(runtime_path.parent,'read'),(output,'write'))],ttl_seconds=25200,
            demands=dict(slots=1,memory_bytes=total_memory,disk_bytes=local_reserve))
        published=PRIMARY/'runs'/q['job_id'];materialized=output/'verified-restoration' if local_restore else PRIMARY/'historical-input-cache'/q['job_id']
        disk_paths=(published,) if local_restore else (published,materialized,materialized.with_name(materialized.name+'-package'))
        if not phased_cas:disk_paths=(PRIMARY/'objects',)+disk_paths
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in disk_paths],ttl_seconds=25200,
            demands=dict(disk_bytes=primary_reserve))
        write(work/'reservations.json',dict(worker=lease,primary=disk));write(work/'declaration.json',q)
        if phased_cas:
            read_scope=cas_module.acquire(main,lease['token'],volume,disk['token'],PRIMARY,'dtl2-'+q['job_id'],
                access='read',required_primary_bytes=primary_reserve,monitor=monitor)
            try:source=read_source()
            finally:cas_module.release(volume,read_scope)
            write(work/'cas-source-read-reservation.json',read_scope)
        else:source=read_source()
        intents=PRIMARY/'runs/study-control/evaluation-intents';intents.mkdir(parents=True,exist_ok=True)
        write(intents/(previous['condition_id']+'-f'+str(frequency)+'-Cal.json'),dict(job_id=q['job_id'],phase='Cal',
            maximum_physical_windows=51,maximum_total_evaluation_windows=317,source_model=q['physical_model'],
            frequency_decision=q['frequency_decision'],Test_launched=False,technical_repeat=False))
        base,base_path=edit('conversion',source);high,_=edit('characterisation-threshold',base,100.)
        characterised,case,job=measure('characterisation',high)
        proposal=evaluation.propose_threshold(case/'native',job,corpus);write(work/'threshold-proposal.json',proposal)
        calibrated=False;selected,selected_path=base,base_path;candidate_result=confirmation_result=None
        if proposal['status']=='candidate':
            selected,selected_path=edit('candidate-threshold',base,proposal['threshold'])
            candidate_result,_,_=measure('candidate',selected)
            confirmation_result,_,_=measure('confirmation',selected)
            calibrated=evaluation.Cal_passed(candidate_result) and evaluation.Cal_passed(confirmation_result)
        require(source_closure(sdk)==before,'Cal_SDK_changed');verify_runtime(runtime)
        write(work/'native-closures.json',dict(all_processes_closed=True,cases=[dict(output=str(p),state=inspect(p/'process/contained')) for p in directories]))
        require(all(inspect(p/'process/contained')['all_processes_closed'] for p in directories),'Cal_child_still_live')
        write(work/'result.json',dict(kind='dendr_timelearner2_Cal_result',schema_version=1,
            condition_id=previous['condition_id'],frequency_hz=frequency,physical_windows=windows[0],
            calibration_success=calibrated,threshold_proposal_status=proposal['status'],
            selected_frozen_model=file_record(selected_path),selected_model_revision=selected['model_revision'],
            selected_threshold=selected['neuron']['metadata']['calibration']['threshold'],
            primary_training_result=q['primary_result'],original_source_model=q['physical_model'],
            source_training_converged=previous['study_converged'],diagnostic_training=not previous['study_converged'],
            initial_declared_training_model_revision=q['initial_declared_training_model_revision'],
            training_final_graph_equals_declared_initial=(None if q['initial_declared_training_model_revision'] is None else
                source['model_revision']==q['initial_declared_training_model_revision']),
            evaluation_wall_seconds_used=time.monotonic()-begun,native_wall_seconds=native_seconds[0],
            evaluation_wall_seconds_remaining=max(0,21600-(time.monotonic()-begun)),
            Test_launched=False,global_preTest_variant_selection_pending=True,native_resources=resources,
            original_Train_changed=False,scientific_trains=0,scientific_verdict=None))
        monitor()
        if phased_cas:
            cas_scope=cas_module.acquire(main,lease['token'],volume,disk['token'],PRIMARY,'dtl2-'+q['job_id'],
                required_primary_bytes=primary_reserve,monitor=monitor)
            write(work/'cas-publication-reservation.json',cas_scope)
        packed=publication.publish_closed_tree({'controller':work},output/'package',published,materialized,
            context,maximum_files=3000,maximum_bytes=source_limit,
            maximum_archive_bytes=primary_reserve-16*1024**2 if local_restore else source_limit+16*1024**2)
        group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
        parent_resources={name:(group/name).read_text() if (group/name).exists() else None
            for name in ('memory.peak','cpu.stat','io.stat')}
        require(parent_resources['memory.peak'] is not None,'Cal_controller_peak_missing')
        write(output/'terminal.json',dict(kind='dendr_timelearner2_Cal_phase_terminal',schema_version=1,
            execution='completed',validity='valid',condition_id=previous['condition_id'],frequency_hz=frequency,physical_windows=windows[0],
            calibration_success=calibrated,Test_launched=False,scientific_trains=0,publication=packed,
            controller_resources=parent_resources,
            replica_publication='pending',scientific_verdict=None))
        retained={'terminal.json':output/'terminal.json','scientific-result.json':work/'result.json',
            'physical-model.json':selected_path}
        for phase in ('characterisation','candidate','confirmation'):
            path=cases/phase/'independent-evaluation.json'
            if path.exists():retained[phase+'-result.json']=path
        for name,path in retained.items():
            write_json_record(published/(name+'.archive.json'),store(path,context),output_root=published)
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),
            scientific_trains=0,automatic_retry=False,scientific_verdict=None));raise
    finally:
        states=[dict(output=str(p),state=inspect(p/'process/contained')) for p in directories
            if (p/'process/contained/request.json').exists()]
        closed=all(row['state']['all_processes_closed'] for row in states)
        write(output/'native-closures.json',dict(all_processes_closed=closed,cases=states))
        if closed:
            if cas_scope:cas_module.release(volume,cas_scope)
            if disk:volume.release(disk['token'],note='Cal source and physical windows preserved; Test not launched')
            if lease:main.release(lease['token'],note='Finite Cal phase, native groups and independent readers closed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path)
    parser.add_argument('--preflight',action='store_true');args=parser.parse_args()
    run(args.controls,preflight=args.preflight)
