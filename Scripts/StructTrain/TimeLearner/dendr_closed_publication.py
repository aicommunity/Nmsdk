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


def run(controls):
    controls=Path(controls).resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert sys.platform=='linux' and controls.parent==BASE/'controls'
    assert q['kind']=='dendr_timelearner2_closed_publication' and q['schema_version']==1
    assert q['job_id']==controls.name and q['unit']=='dendr-timelearner2-'+controls.name
    group=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=BASE/'sdk/native-sdk-20261207-a4';sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    source=Path(q['source']).resolve(strict=True)
    require(source.parent==BASE/'readbacks','study_publication_source_scope')
    output=BASE/'readbacks'/q['job_id'];published=PRIMARY/'runs'/source.name
    materialized=PRIMARY/'historical-input-cache'/source.name
    require(not output.exists() and not published.exists() and not materialized.exists(),'study_publication_requires_new_outputs')
    owner=load(source/'owner.json');proc=Path('/proc')/str(owner['pid'])
    if proc.exists() and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==owner['boot_id']:
        fields=(proc/'stat').read_text().rsplit(')',1)[1].split()
        require(fields[19]!=str(owner['start_ticks']) or fields[0] in ('Z','X'),'study_publication_controller_still_live')
    closure=load(source/'native-closures.json');require(closure['all_processes_closed'] is True,'study_publication_closure_incomplete')
    observed=[]
    for row in closure['cases']:
        case=Path(row['output']).resolve(strict=True)
        require(case.is_relative_to(source/'source-primary/cases'),'study_publication_foreign_case_scope')
        state=inspect(case/'process/contained');require(state['all_processes_closed'],'study_publication_native_still_live')
        observed.append(dict(case=str(case),state=state))
    context=ArchiveContext(PRIMARY,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');context.checked()
    before=source_closure(sdk)
    require(shutil.disk_usage(BASE).free>=18*GIB and shutil.disk_usage(PRIMARY).free>=68*GIB,'study_publication_free_floor')
    output.mkdir();host=Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    try:
        lease=host.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            [(controls,'read'),(source,'read'),(sdk,'read'),(output,'write')]],ttl_seconds=1800,
            demands=dict(slots=1,memory_bytes=2*GIB,disk_bytes=2*GIB))
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (published,materialized)],
            ttl_seconds=1800,demands=dict(disk_bytes=4*GIB))
        write(output/'reservations.json',dict(worker=lease,primary=disk))
        write(output/'fresh-native-closures.json',dict(all_processes_closed=True,cases=observed))
        packed=create({'controller':source},output/'package',maximum_files=20000,maximum_bytes=256*1024**2)
        require(shutil.disk_usage(BASE).free>=16*GIB and shutil.disk_usage(PRIMARY).free>=64*GIB,'study_publication_free_floor')
        published.mkdir();references={}
        for name in ['bundle.json','primary.tar.xz']:
            reference=store(output/'package/bundle'/name,context);references[name]=reference
            write_json_record(published/(name+'.archive.json'),reference,output_root=published)
        restored=restore_native_bundle(published/'bundle.json',materialized,archive_root=context)
        require(source_closure(sdk)==before,'study_publication_sdk_changed')
        result=dict(kind='dendr_timelearner2_closed_publication_result',schema_version=1,
            execution='completed',validity='valid',source=str(source),references=references,
            primary_materialized_controller=str(materialized/'controller'),packing=packed,restoration=restored,
            fresh_native_closures=file_record(output/'fresh-native-closures.json'),source_files_deleted=0,
            native_operations_repeated=0,replica_publication='pending',scientific_verdict=None)
        write(output/'terminal.json',result)
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
    finally:
        if disk:volume.release(disk['token'],note='Closed study tree published without Native repetition')
        if lease:host.release(lease['token'],note='Closed study tree published without Native repetition')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path)
    run(parser.parse_args().controls)
