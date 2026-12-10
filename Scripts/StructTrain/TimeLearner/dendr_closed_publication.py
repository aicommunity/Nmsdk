"""Publish a closed study controller tree without repeating its Native work."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import sys
import traceback

BASE=Path('/home/user/dendr-timelearner2')
HOST=Path('/home/user/timelearner-refactor')
PRIMARY=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB=1024**3


def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def publish_closed_tree(roots,package_output,published,materialized,context,*,maximum_files=20000,maximum_bytes=256*1024**2,
                        maximum_archive_bytes=None):
    """Caller owns reservations and has attested closure of every writer.

    Internal glog file aliases receive the production explicit-link mapping.
    The primary package is then independently materialized from its scoped
    CAS references and restored as regular files, preserving the link records.
    """
    from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create,restore
    from Scripts.StructTrain.TimeLearner.external_archive import store,materialize
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    context.checked()
    packed=create(roots,package_output,maximum_files=maximum_files,maximum_bytes=maximum_bytes,
                  allow_internal_file_aliases=True)
    if maximum_archive_bytes is not None:
        assert type(maximum_archive_bytes) is int and maximum_archive_bytes>0
        assert packed['verification']['archive_bytes']<=maximum_archive_bytes,'study_publication_reserved_archive_budget'
    published.mkdir();references={}
    for logical in ['result.json','bundle/bundle.json','bundle/primary.tar.xz']:
        reference=store(Path(package_output)/logical,context);references[logical]=reference
        sidecar=published/(logical+'.archive.json');sidecar.parent.mkdir(parents=True,exist_ok=True)
        write_json_record(sidecar,reference,output_root=published)
    package_copy=materialized.with_name(materialized.name+'-package')
    package_copy.mkdir()
    for logical,reference in references.items():
        destination=package_copy/logical;destination.parent.mkdir(parents=True,exist_ok=True)
        materialize(reference,destination,context)
    restored=restore(package_copy/'result.json',materialized,restore_links=False)
    context.checked()
    return dict(packing=packed,references=references,package_materialized=str(package_copy),
                restoration=restored,source_files_deleted=0)


def run(controls):
    controls=Path(controls).resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    version=q['schema_version'];assert version in (1,2,3,4)
    elder=version in (1,3)
    worker4=version==4
    BASE=Path('/home/user/dendr-timelearner2') if elder or worker4 else Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
    HOST=Path('/home/user/Nmsdk-experiments') if worker4 else (Path('/home/user/timelearner-refactor') if elder else Path('/media/user/Data/TimeLearnerRefactor'))
    assert sys.platform=='linux' and controls.parent==BASE/'controls'
    assert q['kind']=='dendr_timelearner2_closed_publication'
    if version!=1:assert q['worker_host']==('Worker4' if worker4 else ('Elder' if elder else 'M40'))
    assert q['job_id']==controls.name and q['unit']=='dendr-timelearner2-'+controls.name
    group=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=BASE/'sdk'/({1:'native-sdk-20261207-a4',2:'m40-sdk-20261207-a2',3:'elder-console-20261207-a1',4:'historical-python-support-20261207-a1'}[version])
    sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    source=Path(q['source']).resolve(strict=True)
    require(source.parent==BASE/'readbacks','study_publication_source_scope')
    output=BASE/'readbacks'/q['job_id'];published=PRIMARY/'runs'/source.name
    materialized=PRIMARY/'historical-input-cache'/source.name;package_copy=materialized.with_name(materialized.name+'-package')
    require(not output.exists() and not published.exists() and not materialized.exists() and not package_copy.exists(),
            'study_publication_requires_new_outputs')
    owner=load(source/'owner.json') if version==1 else load(source/'reservation.json')['owner']
    proc=Path('/proc')/str(owner['pid'])
    if proc.exists() and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==owner['boot_id']:
        fields=(proc/'stat').read_text().rsplit(')',1)[1].split()
        require(fields[19]!=str(owner['start_ticks']) or fields[0] in ('Z','X'),'study_publication_controller_still_live')
    closure=load(source/'native-closures.json');require(closure['all_processes_closed'] is True,'study_publication_closure_incomplete')
    observed=[]
    for row in closure['cases']:
        case=Path(row['output']).resolve(strict=True)
        require(case.is_relative_to(source/('source-primary/cases' if version==1 else 'cases')),'study_publication_foreign_case_scope')
        state=inspect(case/'process/contained');require(state['all_processes_closed'],'study_publication_native_still_live')
        observed.append(dict(case=str(case),state=state))
    context=ArchiveContext(PRIMARY,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');context.checked()
    before=source_closure(sdk)
    local_floor=(16 if elder or worker4 else 64)*GIB;primary_reservation=4*GIB if elder or worker4 else GIB//2
    require(shutil.disk_usage(BASE).free>=local_floor+2*GIB and
            shutil.disk_usage(PRIMARY).free>=64*GIB+primary_reservation,'study_publication_free_floor')
    output.mkdir();host=Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    try:
        lease=host.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            [(controls,'read'),(source,'read'),(sdk,'read'),(output,'write')]],ttl_seconds=1800,
            demands=dict(slots=1,memory_bytes=2*GIB,disk_bytes=2*GIB))
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (PRIMARY/'objects',published,materialized,package_copy)],
            ttl_seconds=1800,demands=dict(disk_bytes=primary_reservation))
        write(output/'reservations.json',dict(worker=lease,primary=disk))
        write(output/'fresh-native-closures.json',dict(all_processes_closed=True,cases=observed))
        require(shutil.disk_usage(BASE).free>=local_floor and shutil.disk_usage(PRIMARY).free>=64*GIB,'study_publication_free_floor')
        # This standalone entry imports the frozen production helpers above;
        # the publication function is loaded as part of this pinned module.
        publication=publish_closed_tree({'controller':source},output/'package',published,materialized,context)
        require(source_closure(sdk)==before,'study_publication_sdk_changed')
        result=dict(kind='dendr_timelearner2_closed_publication_result',schema_version=1,
            execution='completed',validity='valid',source=str(source),**publication,
            primary_materialized_controller=str(materialized/'controller'),
            fresh_native_closures=file_record(output/'fresh-native-closures.json'),
            native_operations_repeated=0,replica_publication='pending',scientific_verdict=None)
        if version!=1:result['source_operation_validity']=load(source/'terminal.json')['validity']
        write(output/'terminal.json',result)
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
    finally:
        if disk:volume.release(disk['token'],note='Closed study tree published without Native repetition')
        if lease:host.release(lease['token'],note='Closed study tree published without Native repetition')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path)
    run(parser.parse_args().controls)
