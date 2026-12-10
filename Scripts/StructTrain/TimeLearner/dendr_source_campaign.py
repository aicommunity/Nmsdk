"""Finite historical source measurement through the production Native gate.

This controller imports an immutable SDK and does not change it. Every native
child has a durable launch intent and a bound cgroup. The shared worker/volume
leases remain held unless all declared descendants are confirmed closed.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import sys
import threading
import traceback
from xml.etree import ElementTree as ET

BASE = Path('/home/user/dendr-timelearner2')
HOST_BASE = Path('/home/user/timelearner-refactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True)
    q = json.loads((controls/'request.json').read_bytes())
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_historical_source_campaign' and q['schema_version'] in (1,2)
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    group = Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    sdk = Path(q['sdk']); runtime_path = Path(q['runtime_manifest'])
    assert sdk.parent == BASE/'sdk' and sdk.resolve(strict=True) == sdk
    assert runtime_path.parent.parent == BASE/'readbacks'
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.TimeLearner.dendr_corpus import audit_source_gate
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.dendr_closed_publication import publish_closed_tree
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary')
    context.checked()
    runtime = load(runtime_path); before = source_closure(sdk)
    require(before == runtime['source_closure'], 'dendr_source_campaign_runtime_source_changed')
    verify_runtime(runtime)
    requests = sdk/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/historical-source-requests-v1'
    index = load(requests/'index.json')
    require(file_record(requests/'index.json')['sha256'] == q['request_index_sha256'] and
            index['source_conditions'] == 10 and index['windows'] == 80 and
            index['runtime_execution_allowed'] is False, 'dendr_source_campaign_index')
    prior=None;reused={};technical=[]
    if q['schema_version']==2:
        prior=Path(q['prior_controller']).resolve(strict=True)
        require(prior.parent.parent==PRIMARY/'historical-input-cache' and prior.name=='controller',
                'dendr_source_resume_prior_scope')
        bundle=load(resolve(q['prior_bundle_reference'],context))
        require(bundle['kind']=='compact_native_primary' and bundle['schema_version']==2,
                'dendr_source_resume_prior_wire')
        # Match every restored original byte to the scoped published index.
        for name,record in bundle['members'].items():
            path=prior.parent/name
            require(path.resolve(strict=True).is_relative_to(prior) and not path.is_symlink(),
                    'dendr_source_resume_prior_member_scope')
            actual=file_record(path)
            require(actual['sha256']==record['sha256'] and actual['size']==record['bytes'],
                    'dendr_source_resume_prior_bytes_changed')
        allowed=q['technical_repeat_conditions']
        require(type(allowed) is list and len(allowed)<=1 and len(set(allowed))==len(allowed),
                'dendr_source_resume_technical_scope')
        for case_id in index['conditions']:
            case=prior/'source-primary/cases'/case_id
            if not case.exists():continue
            gate=load(case/'result.json')
            if gate['validity']=='valid' and gate['assertion_status']=='passed':
                audit_source_gate(case);reused[case_id]=case
            else:
                require(case_id in allowed and gate['validity']=='valid' and gate['assertion_status']=='failed',
                        'dendr_source_resume_undeclared_repeat')
                failures=[f.text or '' for f in ET.parse(case/'native.xml').iter('failure')]
                require(len(failures)==1 and 'source_incomplete_or_repeated_packet' in failures[0],
                        'dendr_source_resume_unexpected_native_failure')
                technical.append(case_id)
        require(set(technical)==set(allowed) and len(reused)==4,'dendr_source_resume_expected_coverage')
        slot=q['technical_repeat_slot']
        require(type(slot) is int and 1<=slot<=8,'dendr_source_resume_technical_slot')
        slot_path=PRIMARY/'runs/study-control/technical-repeats'/f'{slot:03}.json'
        require(file_record(slot_path)['sha256']==q['technical_repeat_slot_sha256'],
                'dendr_source_resume_technical_slot_changed')
        slot_record=load(slot_path)
        require(slot_record['kind']=='dendr_timelearner2_technical_repeat_slot' and
                slot_record['study_id']==context.study_id and slot_record['archive_id']==context.archive_id and
                slot_record['slot']==slot and slot_record['original_case_id']==technical[0] and
                slot_record['original_run']==prior.parent.name,'dendr_source_resume_technical_slot_binding')
    local = BASE/'readbacks'/q['job_id']; output = local/'source-primary'
    published = PRIMARY/'runs'/q['job_id']
    assert not published.exists() and not local.exists() and published.parent.is_dir()
    assert shutil.disk_usage(BASE).free >= 16*GIB+GIB and shutil.disk_usage(PRIMARY).free >= 64*GIB+4*GIB
    local.mkdir()
    write(local/'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    host = Reservations.open_existing(HOST_BASE/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(HOST_BASE/'resource-reservations-disk2tb.sqlite3')
    lease = disk_lease = None; thread = None; done = threading.Event(); errors = []; attempts = []; current = [None]
    def guard():
        context.checked()
        require(shutil.disk_usage(BASE).free >= 16*GIB and shutil.disk_usage(PRIMARY).free >= 64*GIB,
                'dendr_source_campaign_disk_floor')
        require((not published.exists() or _allocated_output_bytes(published) <= 4*GIB) and _allocated_output_bytes(local) <= GIB,
                'dendr_source_campaign_output_ceiling')
        host.heartbeat(lease['token'], ttl_seconds=10800)
        volume.heartbeat(disk_lease['token'], ttl_seconds=10800)
    def monitor():
        while not done.wait(10):
            try: guard()
            except BaseException as error:
                errors.append(str(error));write(local/'resource-limit.json', dict(error=str(error)))
                if current[0] is not None:
                    cancel = current[0]/'process/cancel.request'
                    if cancel.parent.is_dir() and not cancel.exists(): cancel.write_text('study source resource limit\n')
                return
    try:
        lease = host.reserve('dtl2-'+q['job_id'], [dict(path=str(p),access=a) for p,a in
            [(controls,'read'),(sdk,'read'),(runtime_path.parent,'read'),(local,'write')]],
            ttl_seconds=10800, demands=dict(slots=1,memory_bytes=4*GIB,disk_bytes=GIB))
        materialized=PRIMARY/'historical-input-cache'/q['job_id']
        disk_resources=[dict(path=str(p),access='write')
            for p in (published,materialized,materialized.with_name(materialized.name+'-package'))]
        if prior is not None:disk_resources.append(dict(path=str(prior),access='read'))
        disk_lease = volume.reserve('dtl2-'+q['job_id'],disk_resources,
            ttl_seconds=10800, demands=dict(disk_bytes=4*GIB))
        write(local/'reservations.json', dict(worker=lease,primary=disk_lease))
        output.mkdir();(output/'specifications').mkdir();(output/'cases').mkdir();(output/'intents').mkdir()
        thread = threading.Thread(target=monitor,daemon=True);thread.start();observations=[]
        for case_id,source in sorted(reused.items()):
            destination=output/'cases'/case_id
            shutil.copytree(source,destination)
            independent=audit_source_gate(destination)
            (output/'reused-readbacks').mkdir(exist_ok=True)
            record_path=output/'reused-readbacks'/(case_id+'.json');write(record_path,independent)
            observations.append(dict(case_id=case_id,independent_readback=file_record(record_path),
                native_repeated=False,original_published_source=str(source)))
        if prior is not None:
            write(output/'prior-publication.json',dict(controller=str(prior),bundle_reference=q['prior_bundle_reference'],
                reused_conditions=sorted(reused),technical_repeat_conditions=technical,
                global_technical_repeat_slots_consumed=1,previous_physical_windows_executed=37))
        for case_id, ref in sorted(index['conditions'].items()):
            if case_id in reused:continue
            guard();require(not errors, 'dendr_source_campaign_resource_stop')
            input_path = requests/ref['path']; binding = file_record(input_path)
            require(input_path.parent == requests and binding['sha256'] == ref['sha256'] and
                    binding['size'] == ref['bytes'], 'dendr_source_campaign_request_changed')
            request = load(input_path)
            require(request['id'] == case_id and request['stage'] == 'historical_measurement' and
                    request['frequency_hz'] == 2000 and len(request['patterns']) == 8,
                    'dendr_source_campaign_condition')
            specification = dict(kind='timelearner_native_test_gate',schema_version=6,
                runtime_manifest=str(runtime_path),source_root=str(sdk),
                expected_test_ids=['DendrSourceOnly.DeclaredFiniteWindows'],maximum_wall_seconds=600,
                asan_options='',cooperative_runtime_capture=True,
                process_limits=dict(memory_bytes=2*GIB,tasks=64),artifact_directories={},
                data_inputs=[dict(name='dendr-source-request.json',path=str(input_path),bytes=binding['size'],sha256=binding['sha256'])])
            spec_path = output/'specifications'/(case_id+'.json');write(spec_path,specification)
            destination = output/'cases'/case_id
            write(output/'intents'/(case_id+'.json'),dict(case_id=case_id,output=str(destination),
                specification=file_record(spec_path),physical_window_limit=8,neuron_instantiated=False))
            attempts.append(destination);current[0]=destination
            result = run_native_gate(spec_path,destination);current[0]=None
            require(result['validity'] == 'valid' and result['assertion_status'] == 'passed',
                    'dendr_source_campaign_native_observation_invalid')
            independent = audit_source_gate(destination)
            write(destination/'independent-source-readback.json',independent)
            observations.append(dict(case_id=case_id,independent_readback=file_record(destination/'independent-source-readback.json')))
            pending = local/'progress.pending';write(pending,dict(stage='source_measurement',completed_conditions=len(observations),declared_conditions=10))
            os.replace(pending,local/'progress.json')
        require(source_closure(sdk)==before and not errors,'dendr_source_campaign_context_changed')
        verify_runtime(runtime)
        terminal=dict(kind='dendr_timelearner2_historical_source_campaign_result',schema_version=1,
            execution='completed',validity='valid',source_conditions=10,physical_windows=80,
            reused_conditions=len(reused),this_attempt_native_windows=8*(10-len(reused)),
            actual_physical_windows_including_prior_failure=85 if prior is not None else 80,
            global_technical_repeat_slots_consumed=1 if prior is not None else 0,
            observations=observations,neuron_instantiated=False,scientific_trains=0,scientific_verdict=None)
        write(output/'terminal.json',terminal)
        # Native writes and their strict immediate readbacks use the local
        # owned tree. Publish only closed bytes to the primary SMB archive;
        # delayed SMB attributes must never cause a repeat of Native windows.
        publication=publish_closed_tree({'source':output},local/'publication',published,materialized,context,
            maximum_bytes=512*1024**2)
        guard()
        write(local/'terminal.json',dict(terminal,**publication,
            primary_materialized_source=str(materialized/'source'),
            replica_publication='pending',local_temporary_source_retained=True))
    except BaseException as error:
        write(local/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
    finally:
        done.set()
        if thread: thread.join(timeout=30)
        closures=[];closed=True
        for destination in attempts:
            directory=destination/'process/contained'
            if not (directory/'request.json').exists():continue
            try:
                state=inspect(directory);closures.append(dict(output=str(destination),state=state))
                closed=closed and state['all_processes_closed']
            except BaseException as error:
                closed=False;closures.append(dict(output=str(destination),error=str(error)))
        write(local/'native-closures.json',dict(all_processes_closed=closed,cases=closures))
        if closed:
            if disk_lease: volume.release(disk_lease['token'],note='All declared study source native groups closed')
            if lease: host.release(lease['token'],note='All declared study source native groups closed')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path)
    run(parser.parse_args().controls)
