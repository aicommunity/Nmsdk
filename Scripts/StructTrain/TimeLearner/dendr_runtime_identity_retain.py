"""Retain a separately admitted Worker4/M40 runtime and its actual libraries."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys


def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def run(controls):
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    m40=q['schema_version']==2
    base=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    host=Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/Nmsdk-experiments')
    assert q['schema_version'] in (1,2) and q['kind']==('dendr_timelearner2_M40_runtime_identity_retention' if m40 else
        'dendr_timelearner2_Worker4_runtime_identity_retention')
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    assert hashlib.sha256((controls/'dendr_closed_publication.py').read_bytes()).hexdigest()==q['publication_sha256']
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    spec=importlib.util.spec_from_file_location('dendr_runtime_retention_publication',controls/'dendr_closed_publication.py')
    publication=importlib.util.module_from_spec(spec);spec.loader.exec_module(publication)
    primary=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    ctx=ArchiveContext(primary,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');ctx.checked()
    runtime_root=base/'readbacks'/('m40-console-reuse-20261210-a1' if m40 else 'worker4-console-reuse-20261210-a1')
    gate_root=base/'readbacks'/('m40-relocated-runtime-gate-20261210-a1' if m40 else 'worker4-relocated-runtime-gate-20261210-a1')
    runtime=load(runtime_root/'NeuroModelerConsole-runtime.json');gate=load(gate_root/'terminal.json')
    require(gate['validity']=='valid' and gate['runtime_fingerprint']==runtime['runtime_fingerprint'] and
        gate['actual_loaded_files_and_whole_group_checked'] and gate['actual_native_model_ticks']==0,
        'runtime_retention_requires_existing_actual_admission')
    before=source_closure(sdk);require(before==runtime['source_closure'],'runtime_retention_source_mismatch')
    output=base/'readbacks'/q['job_id'];require(not output.exists(),'runtime_retention_new_attempt_required');output.mkdir()
    work=output/'source';work.mkdir()
    registry=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    try:
        lease=registry.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(runtime_root,'read'),(gate_root,'read'),(output,'write'))],
            ttl_seconds=1800,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=2*1024**3))
        published=primary/'runs'/q['job_id'];restored=primary/'historical-input-cache'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in
            (primary/'objects',published,restored,restored.with_name(restored.name+'-package'))],
            ttl_seconds=1800,demands=dict(disk_bytes=1024**3))
        require(shutil.disk_usage(base).free>=(66 if m40 else 18)*1024**3 and shutil.disk_usage(primary).free>=65*1024**3,
            'runtime_retention_disk_admission')
        write(work/'reservations.json',dict(worker=lease,primary=disk));verify_runtime(runtime)
        state=inspect(gate_root/'case/process/contained');require(state['all_processes_closed'],'runtime_retention_original_gate_live')
        audit_run_manifest(gate_root/'case/run-manifest.json')
        retained=[];total=0
        for role,records in [('executable',[runtime['executable']]),('app_ini',[runtime['app_ini']]),
                             ('resolved_library',runtime['resolved_libraries'])]:
            for record in records:
                path=Path(record['path']);actual=file_record(path)
                require(actual['sha256']==record['sha256'] and actual['size']==record['size'],'runtime_retention_file_changed')
                total+=actual['size'];require(total<=256*1024**2,'runtime_retention_declared_byte_limit')
                reference=store(path,ctx)
                require(reference['bytes']==actual['size'] and reference['sha256']==actual['sha256'],'runtime_retention_object_mismatch')
                retained.append(dict(role=role,original_file=record,reference=reference))
        require(source_closure(sdk)==before,'runtime_retention_SDK_changed');verify_runtime(runtime)
        write(work/'result.json',dict(kind=('dendr_timelearner2_M40_runtime_identity_retained' if m40 else
            'dendr_timelearner2_Worker4_runtime_identity_retained'),schema_version=1,
            execution='completed',validity='valid',runtime_fingerprint=runtime['runtime_fingerprint'],files=retained,
            retained_bytes_before_deduplication=total,original_gate_closed=state,original_gate_reaudited=True,
            compiler_provenance='original_compiler_bytes_remain_in_original_closed_build_catalogue',
            system_loader_and_libc_deployment_permitted=False,native_operations_repeated=0,scientific_trains=0,scientific_verdict=None))
        packed=publication.publish_closed_tree({'retention':work,'deployment':runtime_root,'gate':gate_root},
            output/'package',published,restored,ctx,maximum_files=300,maximum_bytes=128*1024**2)
        write(output/'terminal.json',dict(kind=('dendr_timelearner2_M40_runtime_retention_terminal' if m40 else
            'dendr_timelearner2_Worker4_runtime_retention_terminal'),schema_version=1,
            execution='completed',validity='valid',runtime_fingerprint=runtime['runtime_fingerprint'],retained_runtime_files=retained,
            publication=packed,native_operations_repeated=0,scientific_trains=0,scientific_verdict=None))
        for name,path in [('scientific-result.json',work/'result.json'),('terminal.json',output/'terminal.json')]:
            write_json_record(published/(name+'.archive.json'),store(path,ctx),output_root=published)
    finally:
        if disk:volume.release(disk['token'],note='Runtime, updated system library bytes and closed admission retained on E')
        if lease:registry.release(lease['token'],note='Closed runtime retention without new Native calls')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path);run(parser.parse_args().controls)
