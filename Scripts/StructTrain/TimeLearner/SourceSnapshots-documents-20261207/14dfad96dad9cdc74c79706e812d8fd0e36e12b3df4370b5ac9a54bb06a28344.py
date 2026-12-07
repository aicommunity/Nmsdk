"""Collect a finite closed cadence/order study onto the identified Data2.

No Native is launched, no original file is deleted, no scientific verdict is
inferred from successful storage. The existing production collector verifies
the whole finite namespace and every retained child binding before and after.
"""
from pathlib import Path
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
import _thread


def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
    if not value:raise ValueError(reason)
def write(p,v):
    with Path(p).open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')


def completed_rows(q,terminal):
    require(terminal['execution']=='completed' and terminal['validity']=='valid',
        'cadence_data2_archive_source_not_completed')
    if q['schema_version']==1:
        rows=terminal['rows']
        require(terminal['completed_cases']==len(rows)==32,'cadence_data2_archive_complete32_required')
        return rows
    if q['schema_version']==4:
        from .linux_frozen_physical_followups import CADENCE_PHASES
        rows=terminal['rows'];expected=q['expected_case_ids']
        require(q['source_protocol']=='cyclic_cadence_32' and type(expected)is list and
            len(expected)==len(set(expected))==32 and set(expected)==set(CADENCE_PHASES) and
            terminal['completed_cases']==terminal['declared_conditions']==len(rows)==32 and
            terminal['unexecuted_phases']==[] and terminal['new_Train']is False and
            terminal['new_threshold_selection']is False and terminal['model_revision']==q['model_revision'] and
            terminal['threshold']==q['threshold'] and {r['phase']for r in rows}==set(expected) and
            all(r['execution']=='completed' and r['validity']=='valid' and r['new_Train']is False and
                r['new_threshold_selection']is False and r['model_revision']==q['model_revision'] and
                r['threshold']==q['threshold'] and r['original_training_outcome']==terminal['original_training_outcome']
                for r in rows),'cadence_data2_archive_cyclic32_source_changed_or_incomplete')
        return rows
    require(q['schema_version']in (2,3) and q['source_protocol']=='balanced_orders' and
        type(q['expected_case_ids'])is list and len(q['expected_case_ids'])==len(set(q['expected_case_ids']))==16,
        'cadence_data2_archive_balanced_case_declaration')
    rows=terminal['cases']
    require(terminal['completed_cases']==len(rows)==16 and terminal['observations']==128 and
        {r['case_id']for r in rows}==set(q['expected_case_ids']) and
        all(r['execution']=='completed' and r['validity']=='valid' and len(r['timing']['trials'])==8 and
            r['design']['protocol_id']=='frozen_eight_pattern_predecessor_balanced_order_and_reset_v1' and
            r['model_revision']==q['model_revision'] and r['threshold']==q['threshold'] and
            r['source_training_outcome']==terminal['original_training_outcome']for r in rows),
        'cadence_data2_archive_balanced_source_incomplete_or_changed')
    return rows


def verify_cadence32_declaration(q,terminal,declaration):
    """Use the original committed condition fingerprints, never a new recipe."""
    rows=completed_rows(q,terminal)
    require(terminal['control_git']['declared_conditions']==q['source_declared_conditions'] and
        terminal['control_git']['before_first_native_call']is True and
        declaration['declared_conditions']==32 and declaration['execution_phases']==q['expected_case_ids'] and
        declaration['not_selected_phases']==[] and declaration['new_Train']is False and
        declaration['new_threshold_selection']is False and
        declaration['original_training_outcome']==terminal['original_training_outcome'] and
        set(declaration['all_conditions'])==set(q['expected_case_ids']) and
        all(declaration['all_conditions'][r['phase']]['binding']['condition_fingerprint']==r['condition_fingerprint']
            for r in rows),'cadence_data2_archive_cyclic32_committed_conditions_changed')


def run(request):
    request=Path(request).resolve(strict=True);C=request.parent;q=load(request);B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id']
    split_version=q.get('schema_version')==3
    cyclic_version=q.get('schema_version')==4
    main_version=split_version or cyclic_version
    allowed_base=B==Path('/home/user/Nmsdk-experiments') or split_version and B==Path('/media/user/Data/TimeLearnerRefactor')
    require(sys.platform=='linux' and allowed_base and B.resolve(strict=True)==B and C==B/'requests'/q['job_id'] and
        A.is_relative_to(B) and not O.exists() and q['kind']=='timelearner_closed_cadence_Data2_archive' and
        type(q['schema_version'])is int and q['schema_version']in (1,2,3,4),
        'cadence_data2_archive_owned_scope')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store,store_data2
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
    from Scripts.StructTrain.TimeLearner.closed_primary_bundle import collect
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'cadence_data2_archive_worker_changed')
    S=Path(q['source']);require(S.parent==B/'readbacks' and S!=O and file_record(S/'terminal.json')==q['source_terminal'],
        'cadence_data2_archive_exact_source')
    terminal=load(S/'terminal.json');rows=completed_rows(q,terminal)
    if cyclic_version:
        declared=Path(q['source_declared_conditions']['path'])
        require(declared.parent.parent==B/'requests' and declared.name=='declared-conditions.json' and
            file_record(declared)==q['source_declared_conditions'],'cadence_data2_archive_cyclic32_declaration_file_changed')
        require(any(Path(entry['path'])==declared.parent and entry['commit']==terminal['control_git']['commit']
            for entry in q['control_repositories']),'cadence_data2_archive_cyclic32_control_pack_missing')
        verify_cadence32_declaration(q,terminal,load(declared))
    directories=[S];frozen_inputs=B/'readbacks'/('captured-inputs-'+q['job_id'])
    if split_version:
        from Scripts.StructTrain.TimeLearner.closed_split_output import verify_closed
        metadata,output=Path(q['source']),Path(verify_closed(B,q['split_output'])['output'])
        require(q['split_output']['terminal']==q['source_terminal'] and
            q['split_output']['unit']==q['source_unit'] and
            q['split_output']['invocation_id']==q['source_invocation_id'] and
            Path(q['split_output']['terminal']['path']).parent==metadata,
            'cadence_data2_archive_split_binding_changed')
        directories.append(output)
    if q['schema_version']in (2,3,4):
        for row in rows:
            parent=Path(row['native_manifest']['path']).parent.parent.parent
            require(parent==output if split_version else parent.parent==B/'readbacks',
                'cadence_data2_archive_case_outside_owned_roots')
            if parent not in directories:directories.append(parent)
        require(len(directories)<=2 and set(map(str,directories))==set(q['source_directories']),
            'cadence_data2_archive_explicit_source_roots_changed')
        require(not frozen_inputs.exists() and type(q['control_repositories'])is list and
            1<=len(q['control_repositories'])<=4 and type(q['auxiliary_records'])is list,
            'cadence_data2_archive_frozen_input_declaration')
    local_floor=32*1024**3
    if main_version:
        local_floor=q['minimum_local_free_bytes']
        require(type(local_floor)is int and local_floor>=(8 if B==Path('/media/user/Data/TimeLearnerRefactor')else 32)*1024**3 and
            type(q['maximum_control_pack_bytes'])is int and 4*1024**2<=q['maximum_control_pack_bytes']<=16*1024**2,
            'cadence_data2_archive_split_limits')
    owner=load(S/'owner.json')
    try:
        fields=Path('/proc',str(owner['pid']),'stat').read_text().rsplit(') ',1)[1].split()
        require(fields[19]!=owner['start_ticks'] or fields[0]in('Z','X'),'cadence_data2_archive_source_controller_live')
    except(FileNotFoundError,ProcessLookupError):pass
    state=dict(line.split('=',1)for line in subprocess.check_output(['systemctl','--user','show',q['source_unit'],
        '-p','InvocationID','-p','MainPID'],text=True).splitlines())
    require(state['InvocationID']in('',q['source_invocation_id']) and state['MainPID']=='0',
        'cadence_data2_archive_source_unit_not_closed')
    data=_data_root(q['data_root']);nas=Path(q['archive_root'])
    require(file_record(nas/'archive.root.json')['sha256']==q['archive_marker_sha256'],'cadence_data2_archive_primary_identity')
    cache=data/'archive-preparation'/q['job_id'];require(not cache.exists(),'cadence_data2_archive_fresh_cache')
    for key in ['memory_bytes','maximum_local_output_bytes','maximum_data_bytes','maximum_source_bytes','maximum_archive_bytes']:
        require(type(q[key])is int and q[key]>0,'cadence_data2_archive_positive_budget:'+key)
    require(q['memory_bytes']<=2*1024**3 and q['maximum_local_output_bytes']<=64*1024**2 and
        q['maximum_data_bytes']>=3*q['maximum_archive_bytes'] and q['maximum_source_bytes']<=32*1024**3,
        'cadence_data2_archive_bounded_request')
    O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],
        executable=str(Path(sys.executable).resolve(strict=True))))
    log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    before=_source_snapshot(A,q['actor_commit']);lease=data_lease=main_lease=None;done=threading.Event();errors=[];thread=None
    main=Reservations.open_existing(B/'resource-reservations.sqlite3')
    if main_version:
        capacity=main.inspect()['capacity']
        require(capacity['slots']>=1 and q['memory_bytes']<=capacity['memory_bytes'] and
            q['maximum_local_output_bytes']<=capacity['disk_bytes'],'cadence_data2_archive_unrepresentable_Main_demand')
    io_pool=Reservations(B/'closed-cadence-data2-io-20261201.sqlite3',capacity=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']))
    data_pool=Reservations(B/'closed-cadence-data2-volume-20261201.sqlite3',capacity=dict(disk_bytes=q['maximum_data_bytes']),disk_root=data)
    def guard():
        require(not errors and not(C/'cancel.request').exists(),'cadence_data2_archive_cancelled_or_guard_failed')
        budget=main.inspect();extra_memory=0 if main_version and main_lease is not None else q['memory_bytes']
        extra_disk=0 if main_version and main_lease is not None else q['maximum_local_output_bytes']
        require(budget['reserved']['memory_bytes']+extra_memory<=budget['capacity']['memory_bytes'] and
            budget['reserved']['disk_bytes']+extra_disk<=budget['capacity']['disk_bytes'],
            'cadence_data2_archive_combined_host_budget')
        require(shutil.disk_usage(B).free>=local_floor and shutil.disk_usage(data).free>=64*1024**3 and
            shutil.disk_usage(nas).free>=8*1024**3+16*1024**2,'cadence_data2_archive_free_floor')
        require(_allocated_output_bytes(O)+(0 if not frozen_inputs.exists()else _allocated_output_bytes(frozen_inputs))<=q['maximum_local_output_bytes'] and
            (not cache.exists()or _allocated_output_bytes(cache)<=q['maximum_archive_bytes']+64*1024**2),
            'cadence_data2_archive_output_limit')
    try:
        if q['schema_version']in (2,3,4):
            from Scripts.StructTrain.TimeLearner.resource_reservations import ReservationError,coalesce_resource_requests
            require(type(q['maximum_wait_seconds'])is int and 0<q['maximum_wait_seconds']<=172800,
                'cadence_data2_archive_wait_bound')
            waiting=time.monotonic()
            while True:
                require(not(C/'cancel.request').exists() and time.monotonic()-waiting<q['maximum_wait_seconds'],
                    'cadence_data2_archive_wait_budget_or_cancel')
                if main_version:guard()
                try:
                    main_lease=main.reserve(q['job_id'],coalesce_resource_requests([
                        *[dict(path=str(p),access='read')for p in directories+[A,C]],dict(path=str(O),access='write'),
                        dict(path=str(frozen_inputs),access='write')]),
                        ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']))
                    break
                except ReservationError as error:
                    if str(error)not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
                    time.sleep(5)
            write(O/'main-reservation.json',main_lease)
        guard();require(shutil.disk_usage(data).free>=64*1024**3+q['maximum_data_bytes'],'cadence_data2_archive_data_admission')
        lease=io_pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [*[(p,'read')for p in directories],(A,'read'),(C,'read'),(O,'write')]],
            ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']))
        data_lease=data_pool.reserve(q['job_id'],[dict(path=str(cache),access='write'),dict(path=str(data/'archive'),access='write')],
            ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_data_bytes']))
        write(O/'reservations.json',dict(local=lease,data=data_lease))
        def watch():
            while not done.wait(5):
                try:
                    io_pool.heartbeat(lease['token'],ttl_seconds=1200);data_pool.heartbeat(data_lease['token'],ttl_seconds=1200)
                    if main_lease is not None:main.heartbeat(main_lease['token'],ttl_seconds=1200)
                    guard()
                except BaseException as e:errors.append(str(e));_thread.interrupt_main();return
        thread=threading.Thread(target=watch,daemon=True);thread.start()
        if q['schema_version']in (2,3,4):
            frozen_inputs.mkdir();captured=[]
            for index,entry in enumerate(q['control_repositories']):
                repository=Path(entry['path'])
                require(repository.parent==B/'requests' and repository!=C,'cadence_data2_archive_control_scope')
                actual=subprocess.check_output(['git','-C',str(repository),'rev-parse','HEAD'],text=True).strip()
                require(actual==entry['commit'],'cadence_data2_archive_control_HEAD_changed')
                subprocess.run(['git','-C',str(repository),'diff','--quiet','HEAD','--'],check=True,capture_output=True)
                packed=subprocess.check_output(['git','-C',str(repository),'pack-objects','--revs','--stdout'],input=(actual+'\n').encode())
                require(len(packed)<=(q['maximum_control_pack_bytes']if main_version else 4*1024**2),
                    'cadence_data2_archive_control_pack_bound')
                path=frozen_inputs/('control-'+str(index)+'.pack');path.write_bytes(packed)
                captured.append(dict(role='exact_control_Git_pack',source=entry,file=file_record(path)))
            if split_version:
                record=q['split_output']['request'];source=Path(record['path'])
                require(file_record(source)==record,'cadence_data2_archive_split_request_changed')
                path=frozen_inputs/'split-source-request.json';path.write_bytes(source.read_bytes())
                require(file_record(source)==record and file_record(path)['sha256']==record['sha256'],
                    'cadence_data2_archive_split_request_changed')
                captured.append(dict(role='exact_split_output_request',source=record,file=file_record(path)))
            for index,record in enumerate(q['auxiliary_records']):
                source=Path(record['path'])
                require(source.is_relative_to(B/'readbacks') and record['size']<=2*1024**2 and
                    file_record(source)==record,'cadence_data2_archive_auxiliary_record_changed')
                path=frozen_inputs/('auxiliary-'+str(index)+'-'+source.name);path.write_bytes(source.read_bytes())
                require(file_record(path)['sha256']==record['sha256'] and file_record(source)==record,
                    'cadence_data2_archive_auxiliary_copy_changed')
                captured.append(dict(role='retained_auxiliary_evidence',source=record,file=file_record(path)))
            write(frozen_inputs/'captured-sources.json',dict(records=captured,original_files_modified=False,new_Native_calls=0))
            directories.append(frozen_inputs);guard()
        results=list(S.glob('*-result.json'));require(len(results)==len(rows),'cadence_data2_archive_result_set')
        for p in results:
            row=load(p);require(file_record(Path(row['native_manifest']['path']))==row['native_manifest'],
                'cadence_data2_archive_source_manifest_changed')
        units=[]
        for p in sorted(p for directory in directories for p in directory.rglob('owned-unit.json')):
            observed=inspect(p.parent);require(observed['all_processes_closed'],'cadence_data2_archive_live_child')
            units.append(dict(directory=str(p.parent),binding=observed['binding']))
        require(len(units)==32,'cadence_data2_archive_expected_bound_groups')
        if cyclic_version:
            require({Path(row['native_manifest']['path']).parent/'process/contained'for row in rows}==
                {Path(unit['directory'])for unit in units},'cadence_data2_archive_cyclic32_unit_coverage')
        roots=[]
        for index,directory in enumerate(directories):
            inventory=snapshot(directory.parent,[directory.name])
            regular=inventory['regular'][directory.name];links=inventory['links'][directory.name]
            roots.append(dict(directory=str(directory),prefix=('cadence'if index==0 else'captured-inputs'if directory==frozen_inputs else'native-output'if split_version else'reused-original'),
                files={n:{k:r[k]for k in ['bytes','sha256']}for n,r in regular.items()},links=links))
        require(sum(r['bytes']for root in roots for r in root['files'].values())<=q['maximum_source_bytes'],
            'cadence_data2_archive_source_limit')
        manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=4 if split_version else 1,base=str(B),
            roots=roots,
            closed_units=units,bounds=dict(maximum_file_bytes=512*1024**2,maximum_total_bytes=q['maximum_source_bytes'],
                maximum_archive_bytes=q['maximum_archive_bytes']),scientific_verdict=None)
        if split_version:manifest['split_output']=q['split_output']
        write(O/'collection-manifest.json',manifest);cache.parent.mkdir(parents=True,exist_ok=True)
        bundle=collect(manifest,cache,guard,lambda name,value:write(O/name,value));guard()
        references={p.name:store_data2(p,data)for p in [cache/'primary.tar.xz',cache/'bundle.json',O/'primary-bundle-proof.json',O/'collection-manifest.json']}
        catalogue_rows=[]
        for row in rows:
            copy=dict(row);native=Path(row['native_manifest']['path']).parent/'native'
            root=next(r for r in roots if native.is_relative_to(Path(r['directory'])))
            copy['native_member_prefix']=root['prefix']+'/'+native.relative_to(Path(root['directory'])).as_posix()
            catalogue_rows.append(copy)
        catalogue=dict(kind='timelearner_closed_frozen_cadence_primary'if q['schema_version']in (1,4) else'timelearner_closed_frozen_orders_primary',
            schema_version=2,storage='explicit_Data2_schema2_objects',
            complete_conditions=len(rows),complete_observations=8*len(rows),logical_members=len(bundle['members']),objects=references,
            source_terminal=q['source_terminal'],source_training_outcome=terminal['original_training_outcome'],
            model_revision=terminal['model_revision']if q['schema_version']in (1,4) else q['model_revision'],rows=catalogue_rows,new_Train=False,new_Native_calls=0,
            independent_primary_reader_complete=False,temporal_figures_complete=False,scientific_verdict=None)
        write_json_record(O/'catalogue.json',catalogue,output_root=O);catalogue_reference=store(O/'catalogue.json',nas)
        publication_root=nas/('experiments/2026-12-02'if main_version else'experiments/2026-12-01')
        publication_root.mkdir(parents=True,exist_ok=True)
        target=publication_root/(q['job_id']+'.json')
        published=write_json_record(target,catalogue,output_root=publication_root)['file']
        require(published['sha256']==catalogue_reference['sha256'] and published['size']==catalogue_reference['bytes'],
            'cadence_data2_archive_catalogue_named_and_object_bytes_differ');guard()
        require(_source_snapshot(A,q['actor_commit'])==before,'cadence_data2_archive_actor_changed')
        write(O/'terminal.json',dict(execution='completed',validity='bytes_and_closure_verified',catalogue=catalogue_reference,
            catalogue_relative_path=target.relative_to(nas).as_posix(),objects_on_Data2=True,
            archive_bytes=bundle['archive_bytes'],logical_members=len(bundle['members']),original_files_not_deleted=True,
            source_outcome_unchanged=True,independent_reader_and_figures_pending=True,new_Native_calls=0,scientific_verdict=None))
    except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),monitor_errors=errors,new_Native_calls=0));raise
    finally:
        done.set()
        if thread is not None:thread.join(timeout=10)
        if data_lease is not None:data_pool.release(data_lease['token'],note='Owned archive writer closed; sources and proof files retained.')
        if lease is not None:io_pool.release(lease['token'],note='I/O only; no Native launched or source deleted.')
        if main_lease is not None:main.release(main_lease['token'],note='Exclusive archive batch closed; all original scientific files retained.')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('request',type=Path)
    run(parser.parse_args(argv).request)


if __name__=='__main__':
    sys.dont_write_bytecode=True
    main()
