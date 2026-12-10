"""Retain pilot lookup refs and exact stop reason after its controller closes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def run(controls):
    base=Path('/home/user/dendr-timelearner2');host=Path('/home/user/timelearner-refactor')
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert q['kind']=='dendr_timelearner2_Jump12_closed_pilot_finalizer' and q['schema_version']==1
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    name=q['source_job_id'];assert name and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in name)
    source=base/'readbacks'/name;sdk=base/'sdk/historical-python-support-20261207-a1'
    sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    primary=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    ctx=ArchiveContext(primary,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');ctx.checked()
    end=load(source/'terminal.json');closures=load(source/'native-closures.json')
    require(end['execution']=='completed' and end['validity']=='valid' and closures['all_processes_closed'],
        'pilot_finalizer_source_not_completed')
    require(all(inspect(Path(c['output'])/'process/contained')['all_processes_closed'] for c in closures['cases']),
        'pilot_finalizer_source_group_still_live')
    before=source_closure(sdk);output=base/'readbacks'/q['job_id'];require(not output.exists(),'pilot_finalizer_new_output_required');output.mkdir()
    registry=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    try:
        lease=registry.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(source,'read'),(output,'write'))],ttl_seconds=1800,
            demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=1024**3))
        published=primary/'runs'/name;own=primary/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in
            (primary/'objects',published,own)],ttl_seconds=1800,demands=dict(disk_bytes=64*1024**2))
        write(output/'reservations.json',dict(worker=lease,primary=disk))
        science=load(source/'source/result.json');declaration=load(source/'source/declaration.json')
        execution=load(source/'source/cases/train/native/execution.json')
        index=load(resolve(end['publication']['references']['bundle/bundle.json'],ctx))
        require(end['publication']['packing']['verification']['all_original_bytes_verified'] and
            science['full_source_join_verified'],'pilot_finalizer_full_source_not_verified')
        snapshot=Path(science['source_snapshot']['path']);require(snapshot.is_relative_to(source/'source'),'pilot_finalizer_snapshot_scope')
        files={'terminal.json':source/'terminal.json','scientific-result.json':source/'source/result.json',
            'training-job.json':source/'source/cases/train/native/job.json','physical-model.json':snapshot}
        refs={}
        for logical,path in files.items():
            record=file_record(path)
            if logical!='terminal.json':
                member='controller/'+path.relative_to(source/'source').as_posix()
                require(index['members'][member]==dict(bytes=record['size'],sha256=record['sha256']),
                    'pilot_finalizer_index_member_changed')
            reference=store(path,ctx);refs[logical]=reference;sidecar=published/(logical+'.archive.json')
            if sidecar.exists():require(load(sidecar)==reference,'pilot_finalizer_existing_lookup_changed')
            else:write_json_record(sidecar,reference,output_root=published)
        require('/' not in execution['package_path'],'pilot_finalizer_package_path_scope')
        package=load(source/'source/cases/train/native'/execution['package_path'])
        require(package['model_revision']==science['actual_model_revision']==execution['model_revision'] and
            package['training_outcome']==science['native_training_outcome'],'pilot_finalizer_package_identity')
        summary=dict(kind='dendr_timelearner2_closed_pilot_stop_summary',schema_version=1,
            condition_id=science['condition_id'],frequency_hz=science['frequency_hz'],
            native_training_outcome=package['training_outcome'],native_stop_reason=package['reason'],
            actual_model_revision=package['model_revision'],initial_declared_model_revision=declaration['initial_model_revision'],
            actual_graph_equals_declared_initial=package['model_revision']==declaration['initial_model_revision'],
            trained_inputs=package['trained_inputs'],physical_windows=science['physical_windows'],
            native_training_windows=science['native_training_windows'],final_windows=science['final_windows'],
            study_converged=science['study_converged'],source_refs=refs,native_operations_repeated=0,
            training_configuration=package['configuration'],scientific_trains=0,scientific_verdict=None)
        require(source_closure(sdk)==before,'pilot_finalizer_SDK_changed')
        write(output/'result.json',summary);reference=store(output/'result.json',ctx)
        own.mkdir();write_json_record(own/'summary.json.archive.json',reference,output_root=own)
        write(output/'terminal.json',dict(execution='completed',validity='valid',summary=reference,
            source_job_id=name,native_operations_repeated=0,scientific_trains=0,scientific_verdict=None))
    finally:
        if disk:volume.release(disk['token'],note='Completed pilot lookups and original stop reason retained')
        if lease:registry.release(lease['token'],note='One closed source package read; no model calls')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path);run(parser.parse_args().controls)
