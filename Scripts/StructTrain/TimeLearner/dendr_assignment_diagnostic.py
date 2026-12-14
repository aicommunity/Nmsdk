"""One retained first-group diagnostic on M40; reuse completed source audit."""
import hashlib
import json
from pathlib import Path
import sys
import time
import uuid
import shutil
import importlib.util


def run(controls):
    sys.dont_write_bytecode=True;controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    executor=q.get('worker_host','M40');assert executor in ('M40','Worker4')
    base=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work' if executor=='M40' else '/home/user/dendr-timelearner2')
    host=Path('/media/user/Data/TimeLearnerRefactor' if executor=='M40' else '/home/user/Nmsdk-experiments')
    assert sys.platform=='linux' and controls.parent==base/'controls' and controls.name==q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/dendr-timelearner2-'+q['job_id']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize,store
    from Scripts.StructTrain.TimeLearner.tree_primary_bundle import restore
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['storage_id'],'primary');root=ctx.checked();before=source_closure(sdk)
    output=base/'readbacks'/q['job_id'];published=root/'runs'/q['job_id'];main=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    deadline=time.monotonic()+600
    while time.monotonic()<deadline:
        m=Reservations.read_snapshot(host/'resource-reservations.sqlite3')['available']
        v=Reservations.read_snapshot(host/'resource-reservations-disk2tb.sqlite3')['available']
        if m['slots']<1 or m['memory_bytes']<1024**3 or m['disk_bytes']<128*1024**2 or v['disk_bytes']<64*1024**2:
            time.sleep(5);continue
        require(shutil.disk_usage(base).free>=64*1024**3+128*1024**2 and
            shutil.disk_usage(root).free>=64*1024**3+64*1024**2,'assignment_diagnostic_disk_floor')
        try:
            attempt='dtl2-assignment-diagnostic-'+uuid.uuid4().hex
            lease=main.reserve(attempt,[dict(path=str(output),access='write'),dict(path=str(sdk),access='read')],
                ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=128*1024**2))
            disk=volume.reserve(attempt,[dict(path=str(p),access='write') for p in (root/'objects',published)],
                ttl_seconds=1200,demands=dict(disk_bytes=64*1024**2))
            break
        except ReservationError as e:
            if lease:main.release(lease['token'],note='Diagnostic resource race; no DATA read');lease=None
            if str(e) not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
            time.sleep(5)
    require(lease is not None and disk is not None,'assignment_diagnostic_resources_not_admitted')
    output.mkdir()
    try:
        end=load(resolve(q['terminal'],ctx));science=load(resolve(q['scientific_result'],ctx))
        require(end['execution']=='completed' and end['validity']=='valid' and science['full_source_join_verified'] and
            science['native_execution_attested_separately'] and science['condition_id']==q['condition_id'] and
            science['physical_windows']==6 and science['postrestore_status']=='original_references_incomplete',
            'assignment_diagnostic_closed_case_required')
        refs=end['publication']['references'];index=load(resolve(refs['bundle/bundle.json'],ctx))
        require(sum(r['bytes'] for r in index['members'].values())<=32*1024**2 and index['archive_bytes']<=1024**2,
            'assignment_diagnostic_source_size_not_admitted')
        require(index['members']['controller/result.json']==dict(bytes=q['scientific_result']['bytes'],sha256=q['scientific_result']['sha256']),
            'assignment_diagnostic_source_result_join')
        pack=output/'package';pack.mkdir()
        for logical,ref in refs.items():
            path=pack/logical;path.parent.mkdir(parents=True,exist_ok=True);materialize(ref,path,ctx)
        restored=output/'restored';proof=restore(pack/'result.json',restored,restore_links=False)
        member='controller/cases/train/native/composite-measurements/group-000001.json'
        r=file_record(restored/member);require(index['members'][member]==dict(bytes=r['size'],sha256=r['sha256']),
            'assignment_diagnostic_group_index_join')
        group=load(restored/member);selection=group['selection'];native=group['native_group']
        geometry=selection['geometry'] if selection is not None else None
        result=dict(kind='dendr_timelearner2_first_assignment_diagnostic',schema_version=1,
            source_job=q['source_job'],condition_id=q['condition_id'],source_terminal=q['terminal'],
            source_scientific_result=q['scientific_result'],source_primary=refs['bundle/primary.tar.xz'],
            group_member=member,group_record=dict(bytes=r['size'],sha256=r['sha256']),
            restoration=proof,logical_request=group['logical_request'],purpose=group['purpose'],
            complete_group=group['complete_group'],group_state=group['group_state'],consumed=group['consumed'],
            training_requested_at_consume=group['training_requested_at_consume'],rejection_reason=group['rejection_reason'],
            native_group_assignment=native.get('assignment') if native is not None else None,
            declared_window_selection=selection,declared_window_geometry=geometry,
            method_specification=group['method_specification'],counters=group['counters'],
            measurement_present=group['measurement'] is not None,
            prior_full_source_independent_replay_reused=True,new_raw_signal_replay_performed=False,
            native_model_calls=0,source_unchanged=source_closure(sdk)==before,scientific_generalization=None)
        if q.get('control_analysis_sha256'):
            helper=controls/'control_analysis.py'
            require(hashlib.sha256(helper.read_bytes()).hexdigest()==q['control_analysis_sha256'],
                'assignment_control_analysis_changed')
            full='Scripts.StructTrain.TimeLearner.dendr_control_geometry'
            spec=importlib.util.spec_from_file_location(full,helper);module=importlib.util.module_from_spec(spec)
            sys.modules[full]=module;spec.loader.exec_module(module)
            result.update(schema_version=2,control_analysis=module.analyze(group,restored/'controller/cases/train/native'),
                new_raw_signal_replay_performed=True,source_unchanged=source_closure(sdk)==before)
        require(result['source_unchanged'],'assignment_diagnostic_SDK_changed')
        write_json_record(output/'result.json',result,output_root=output);published.mkdir()
        ref=store(output/'result.json',ctx);write_json_record(published/'diagnostic.json.archive.json',ref,output_root=published)
        write_json_record(output/'terminal.json',dict(execution='completed',validity='valid',reference=ref,native_model_calls=0),output_root=output)
    except BaseException as e:
        write_json_record(output/'failure.json',dict(error=repr(e),native_model_calls=0,automatic_retry=False),output_root=output);raise
    finally:
        if disk:volume.release(disk['token'],note='One retained-group diagnostic closed; no Native')
        if lease:main.release(lease['token'],note='One retained-group diagnostic and source restoration closed')


if __name__=='__main__':run(sys.argv[1])
