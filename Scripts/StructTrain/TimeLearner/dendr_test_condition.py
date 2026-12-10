"""Locked Test257 + Historical8 + one fresh cold target; no training or Cal.

The immutable global choice and all 160 comparison models must be locked
before any model call. Every physical window belongs to the existing 317
window allowance, including failed attempts. There is no automatic retry.
"""
import argparse
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

BASE=Path('/home/user/dendr-timelearner2')
PRIMARY=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB=1024**3


def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def read_locked_model(context,item,q,main,lease):
    """Full retained DATA readers require this process's positive Main lease."""
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    from Scripts.StructTrain.TimeLearner import dendr_evaluation_lock as locking
    owned=main.owned_lease(lease['token'])
    require(owned['state']=='held' and owned['demands']['slots']>=1 and
        owned['demands']['memory_bytes']>=GIB,'Test_source_requires_positive_owned_Main')
    require(item['sources']['Cal_result']==q['Cal_result'] and item['sources']['frozen_model']==q['physical_model'],
        'Test_source_reference_not_locked')
    require(locking.frozen_entry(context,item['sources'])==item,'Test_actual_Train_Cal_source_changed_after_lock')
    model=load(resolve(q['physical_model'],context))
    require(model['model_revision']==item['selection_row']['frozen_revision'],'Test_frozen_revision_changed')
    return model


def run(controls,*,preflight=False):
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert q['kind']=='dendr_timelearner2_locked_condition_Test' and q['schema_version']==2
    assert q['worker_host'] in ('Elder','Jump12','Worker4','M40')
    elder=q['worker_host']=='Elder';worker4=q['worker_host']=='Worker4'
    assert hashlib.sha256((controls/'dendr_execution_profiles.py').read_bytes()).hexdigest()==q['files']['dendr_execution_profiles.py']
    profile_spec=importlib.util.spec_from_file_location('dendr_pinned_Test_profiles',controls/'dendr_execution_profiles.py')
    profiles=importlib.util.module_from_spec(profile_spec);profile_spec.loader.exec_module(profiles)
    profile=profiles.test_profile(q['worker_host'],q['frequency_hz']);assert q['execution_profile']==profile
    BASE=Path(profile['base']);host=Path(profile['host_root'])
    assert controls.parent==BASE/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    unit=q['unit']+('-preflight' if preflight else '')
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+unit+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    for name,sha in q['files'].items():assert hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha
    sdk=BASE/'sdk'/profile['sdk_id']
    sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    import Scripts.StructTrain.TimeLearner as package_namespace
    for name in ('contained_process','contained_runner','dendr_evaluation','dendr_variant_selection',
                 'dendr_evaluation_lock','dendr_closed_publication'):
        full='Scripts.StructTrain.TimeLearner.'+name
        spec=importlib.util.spec_from_file_location(full,controls/(name+'.py'));module=importlib.util.module_from_spec(spec)
        sys.modules[full]=module;spec.loader.exec_module(module);setattr(package_namespace,name,module)
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,applied_loader_environment
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import inspect,resource_usage
    from Scripts.StructTrain.TimeLearner.operational_diagnostics import permits_positive_audit
    from Scripts.StructTrain.TimeLearner import dendr_evaluation as evaluation,dendr_evaluation_lock as locking
    from Scripts.StructTrain.TimeLearner.dendr_closed_publication import publish_closed_tree
    context=ArchiveContext(PRIMARY,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');context.checked()
    lock=load(resolve(q['preTest_lock'],context));proposal=load(resolve(q['variant_proposal'],context))
    require(lock['proposal_reference']==q['variant_proposal'],'Test_proposal_reference_changed')
    item=locking.check(lock,proposal,identity=q['condition_id'],frequency=q['frequency_hz'],
        Cal_result=q['Cal_result'],frozen_model=q['physical_model'])
    corpus=load(controls/'corpus.json');f=q['frequency_hz']
    require(f==corpus['frequency_hz'] and (not worker4 or f==2000),'Test_worker4_only_2000Hz_resource_profile')
    prefix=sdk/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2'
    condition=load(prefix/'method-matrix-source-v1'/(q['condition_id']+'.json'))
    require(corpus==load(prefix/'measured-corpus-v1'/('span'+str(condition['nominal_span_ms'])+'-f'+str(f)+'.json')),
        'Test_pinned_corpus_changed')
    runtime_id=profile['runtime_id']
    runtime_path=BASE/'readbacks'/runtime_id/'NeuroModelerConsole-runtime.json'
    runtime=load(runtime_path);before=source_closure(sdk)
    require(before==runtime['source_closure'],'Test_source_runtime_mismatch');verify_runtime(runtime)
    if not elder:
        gate=load(resolve(q['runtime_admission'],context))
        require(gate['validity']=='valid' and gate['runtime_fingerprint']==runtime['runtime_fingerprint'] and
            gate['actual_loaded_files_and_whole_group_checked'],'Test_runtime_not_admitted')
    gate=load(resolve(q['lock_contract_admission'],context))
    require(gate['kind']=='dendr_timelearner2_Test_lock_contract_admission' and gate['validity']=='valid' and
        gate['failures']==gate['errors']==gate['skipped']==0 and gate['tests']>=10,'Test_lock_contracts_not_admitted')
    gate=load(resolve(q['execution_contract_admission'],context))
    require(gate['kind']=='dendr_timelearner2_Test_execution_contract_admission' and gate['validity']=='valid' and
        gate['tests']==6 and gate['failures']==gate['errors']==gate['skipped']==0 and
        gate['real_source_readers_inside_positive_owned_Main'] is True and
        len(gate['actual_retained_Cal_sources'])==8 and gate['native_model_calls']==0,
        'Test_execution_contracts_not_admitted')
    main=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    if preflight:
        output=BASE/'readbacks'/(q['job_id']+'-preflight');require(not output.exists(),'Test_preflight_new_attempt_required')
        output.mkdir();lease=main.reserve('dtl2-'+q['job_id']+'-preflight',
            [dict(path=str(p),access=a) for p,a in ((controls,'read'),(sdk,'read'),(output,'write'))],
            ttl_seconds=600,demands=dict(slots=1,memory_bytes=GIB,disk_bytes=64*1024**2))
        try:
            read_locked_model(context,item,q,main,lease)
            write(output/'terminal.json',dict(kind='dendr_timelearner2_locked_Test_preflight',schema_version=1,
                execution='completed',validity='valid',condition_id=q['condition_id'],frequency_hz=f,
                all_160_comparison_models_locked=True,own_actual_Train_Cal_join_checked=True,
                native_model_calls=0,physical_windows=0,scientific_trains=0,scientific_verdict=None))
        finally:main.release(lease['token'],note='Test launch guard passed without Native model calls')
        return
    local_floor=profile['local_floor_bytes'];source_limit=profile['source_ceiling_bytes']
    local_reserve=profile['worker_disk_bytes'];primary_reserve=profile['primary_disk_bytes']
    total_memory=profile['worker_memory_bytes'];native_memory=profile['native_memory_bytes']
    parent_memory=total_memory-native_memory
    available=int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')))*1024
    require(available>=total_memory+GIB and shutil.disk_usage(BASE).free>=local_floor+local_reserve and
        shutil.disk_usage(PRIMARY).free>=64*GIB+primary_reserve,'Test_memory_or_disk_admission')
    output=BASE/'readbacks'/q['job_id'];require(not output.exists(),'Test_new_attempt_required');output.mkdir()
    work=output/'source';work.mkdir();cases=work/'cases';cases.mkdir()
    lease=disk=None;directories=[];resources=[];results={};windows=0;last=0.
    begun=time.monotonic();remaining=item['evaluation_wall_seconds_remaining'];deadline=begun+remaining
    def monitor(state=None):
        nonlocal last
        if time.monotonic()-last<5:return
        require(shutil.disk_usage(BASE).free>=local_floor and shutil.disk_usage(PRIMARY).free>=64*GIB,'Test_disk_floor')
        require(sum(p.stat().st_size for p in work.rglob('*') if p.is_file() and not p.is_symlink())<=source_limit,
            'Test_declared_source_ceiling')
        if lease:main.heartbeat(lease['token'],ttl_seconds=25200)
        if disk:volume.heartbeat(disk['token'],ttl_seconds=25200)
        last=time.monotonic()
    try:
        lease=main.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(runtime_path.parent,'read'),(output,'write'))],ttl_seconds=25200,
            demands=dict(slots=1,memory_bytes=total_memory,disk_bytes=local_reserve))
        published=PRIMARY/'runs'/q['job_id'];materialized=output/'primary-verified-cache'
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in
            (PRIMARY/'objects',published)],ttl_seconds=25200,demands=dict(disk_bytes=primary_reserve))
        model=read_locked_model(context,item,q,main,lease)
        write(work/'reservations.json',dict(worker=lease,primary=disk));write(work/'declaration.json',q)
        intents=PRIMARY/'runs/study-control/evaluation-intents';intents.mkdir(parents=True,exist_ok=True)
        write(intents/(q['condition_id']+'-f'+str(f)+'-Test.json'),dict(job_id=q['job_id'],phase='Test_Historical_Cold',
            preTest_lock=q['preTest_lock'],variant_proposal=q['variant_proposal'],Cal_result=q['Cal_result'],
            frozen_model=q['physical_model'],maximum_new_physical_windows=266,
            Cal_physical_windows_already_used=item['Cal_physical_windows'],maximum_total_physical_windows=317,
            threshold_changes_permitted=False,automatic_retry=False))
        for phase in ('Test','Historical','ColdTarget'):
            require(deadline-time.monotonic()>=1,'Test_remaining_evaluation_wall_budget_exhausted')
            job=evaluation.make_job(model,corpus,phase,q['job_id']+'/'+phase)
            require(item['Cal_physical_windows']+windows+len(job['trials'])<=317,'Test_total_physical_budget_exceeded')
            case=cases/phase;case.mkdir();write(case/'job.json',job);directories.append(case)
            windows+=len(job['trials'])
            subprocess.run(['systemctl','--user','set-property','--runtime',q['unit']+'.service',
                'MemoryMax='+str(parent_memory)],check=True)
            with applied_loader_environment(runtime):
                process=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-physical-model-evaluate',
                    str(case/'job.json'),'--timelearner-output',str(case/'native')],Path(runtime['executable']['path']).parent,
                    case/'process',maximum_wall_seconds=deadline-time.monotonic(),memory_bytes=native_memory,
                    tasks=128,cooperative_capture=True,monitor=monitor,resource_usage=True)
            require(process['execution']=='completed' and process['all_processes_closed'] and
                process['ownership_scope']=='bound_cgroup' and process['runtime_provenance']=='loaded_files_captured' and
                permits_positive_audit(case/'process',process.get('operational_diagnostics')),'Test_native_process_not_verified')
            usage=resource_usage(case/'process/contained');write(case/'resources.json',usage)
            resources.append(dict(phase=phase,wall_seconds=process['wall_seconds'],usage=usage))
            require(all(inspect(p/'process/contained')['all_processes_closed'] for p in directories),'Test_native_still_live_before_reader')
            subprocess.run(['systemctl','--user','set-property','--runtime',q['unit']+'.service',
                'MemoryMax='+str(total_memory)],check=True)
            result=(evaluation.audit_cold_target(case/'native',job,corpus) if phase=='ColdTarget' else
                evaluation.audit_batch(case/'native',job,corpus,phase))
            write(case/'independent-evaluation.json',result);results[phase]=result;gc.collect();monitor()
        replay=evaluation.compare_cold_replay(cases/'Test/native',cases/'ColdTarget/native')
        write(work/'cold-replay-comparison.json',replay)
        require(source_closure(sdk)==before,'Test_SDK_changed');verify_runtime(runtime)
        require(all(inspect(p/'process/contained')['all_processes_closed'] for p in directories),'Test_native_still_live')
        write(work/'native-closures.json',dict(all_processes_closed=True,cases=[dict(output=str(p),
            state=inspect(p/'process/contained')) for p in directories]))
        write(work/'result.json',dict(kind='dendr_timelearner2_locked_Test_result',schema_version=1,
            condition_id=q['condition_id'],frequency_hz=f,preTest_lock=q['preTest_lock'],variant_proposal=q['variant_proposal'],
            Cal_result=q['Cal_result'],frozen_model=q['physical_model'],frozen_model_revision=model['model_revision'],
            Cal_physical_windows=item['Cal_physical_windows'],new_physical_windows=windows,
            total_evaluation_physical_windows=item['Cal_physical_windows']+windows,
            Test=results['Test'],Historical=results['Historical'],ColdTarget=results['ColdTarget'],cold_replay=replay,
            diagnostic_training=item['diagnostic_training'],calibration_success=item['selection_row']['calibration_success'],
            scientific_trains=0,native_execution_attested_separately=True,
            threshold_or_variant_changed=False,original_Train_or_Cal_changed=False,
            evaluation_wall_seconds_used=time.monotonic()-begun,native_resources=resources,scientific_verdict=None))
        packed=publish_closed_tree({'controller':work},output/'package',published,materialized,context,
            maximum_files=3000,maximum_bytes=source_limit,maximum_archive_bytes=profile['maximum_archive_bytes'])
        group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
        parent_resources={name:(group/name).read_text() if (group/name).exists() else None
            for name in ('memory.peak','cpu.stat','io.stat')}
        require(parent_resources['memory.peak'] is not None,'Test_controller_peak_missing')
        write(output/'terminal.json',dict(kind='dendr_timelearner2_locked_Test_terminal',schema_version=1,
            execution='completed',validity='valid',condition_id=q['condition_id'],frequency_hz=f,
            total_evaluation_physical_windows=item['Cal_physical_windows']+windows,scientific_trains=0,
            publication=packed,controller_resources=parent_resources,replica_publication='pending',scientific_verdict=None))
        retained={'terminal.json':output/'terminal.json','scientific-result.json':work/'result.json'}
        retained.update({phase+'-result.json':cases/phase/'independent-evaluation.json' for phase in results})
        for name,path in retained.items():write_json_record(published/(name+'.archive.json'),store(path,context),output_root=published)
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),
            physical_windows_reserved=windows,Cal_physical_windows_already_used=item['Cal_physical_windows'],
            scientific_trains=0,automatic_retry=False,automatic_frequency_promotion=False,scientific_verdict=None));raise
    finally:
        states=[dict(output=str(p),state=inspect(p/'process/contained')) for p in directories
            if (p/'process/contained/request.json').exists()]
        closed=all(row['state']['all_processes_closed'] for row in states)
        write(output/'native-closures.json',dict(all_processes_closed=closed,cases=states))
        if closed:
            if disk:volume.release(disk['token'],note='Locked Test and cold replay writers closed; retained primary unchanged')
            if lease:main.release(lease['token'],note='Locked Test, single cold replay and full readers closed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path)
    parser.add_argument('--preflight',action='store_true');args=parser.parse_args();run(args.controls,preflight=args.preflight)
