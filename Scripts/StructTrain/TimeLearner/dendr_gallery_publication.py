"""Publish an already closed Elder or M40 gallery; never start models or renderers."""
import json
import hashlib
import importlib.util
import shutil
from pathlib import Path
import subprocess
import sys


def publish(source_job,job,worker_host="Elder"):
    assert sys.platform=='linux'
    for value in (source_job,job):
        assert 0<len(value)<=180 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in value)
    assert worker_host in ('Elder','M40','Worker4');m40=worker_host=='M40';worker4=worker_host=='Worker4'
    sys.dont_write_bytecode=True;base=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    sdk=base/'sdk'/('historical-python-support-20261207-a1' if worker_host!='Elder' else 'elder-console-20261207-a1');sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create,restore
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    controls=base/'controls'/source_job;source=base/'readbacks'/source_job;q=load(controls/'request.json')
    require(q.get('worker_host','Elder')==worker_host,'gallery_publication_wrong_executor')
    unit=q['unit'] if q['unit'].endswith('.service') else q['unit']+'.service'
    p=subprocess.run(['systemctl','--user','show',unit,'-p','MainPID','-p','ActiveState'],capture_output=True,text=True)
    state=dict(line.split('=',1) for line in p.stdout.splitlines() if '=' in line)
    require(state.get('MainPID','0')=='0' and state.get('ActiveState')=='inactive','gallery_producer_not_closed')
    extended=q['schema_version']==2;resources=None
    if extended:
        for name,sha in q['files'].items():require(hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha,'gallery_packet_changed')
        full='Scripts.StructTrain.TimeLearner.dendr_gallery_phases'
        spec=importlib.util.spec_from_file_location(full,controls/'dendr_gallery_phases.py')
        module=importlib.util.module_from_spec(spec);sys.modules[full]=module;spec.loader.exec_module(module)
        resources=module.profile(q['source_phase'],worker_host)
        require(q['kind']=='dendr_timelearner2_retained_phase_figure_request' and q['execution_profile']==resources,
            'gallery_publication_profile_changed')
    require(extended or not worker4,'gallery_Worker4_requires_bounded_phase_profile')
    count=resources['observations'] if extended else 17
    ttl=resources['maximum_wall_seconds'] if extended else 1800
    local_reserve=resources['publisher_disk_bytes'] if extended else 2*1024**3
    require(shutil.disk_usage(base).free>=(64 if m40 else 16)*1024**3+local_reserve,'gallery_publication_disk_floor')
    end=load(source/'terminal.json')
    require(end['execution']=='completed' and end['validity']=='valid' and end['native_model_calls']==0 and
        end['observations']==count and end['renderer_invocations']==2*count and
        (not extended or end['source_phase']==q['source_phase']),'gallery_not_complete')
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['storage_id'],'primary');root=ctx.checked()
    output=base/'readbacks'/job;require(not output.exists(),'gallery_publication_new_attempt_required');output.mkdir()
    host=Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/Nmsdk-experiments' if worker4 else '/home/user/timelearner-refactor')
    main=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');m=d=None
    try:
        m=main.reserve('dtl2-'+job,[dict(path=str(source),access='read'),dict(path=str(output),access='write')],
            ttl_seconds=ttl,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=local_reserve))
        published=root/'runs'/job
        d=volume.reserve('dtl2-'+job,[dict(path=str(p),access='write') for p in (root/'objects',published)],
            ttl_seconds=ttl,demands=dict(disk_bytes=1024**3))
        expected={str(i)+'-'+kind for i in range(count) for kind in ('soma','lt_potential')}
        require({p.name for p in (source/'figures').iterdir()}==expected,'gallery_extra_or_missing_batch')
        for i in range(count):
            digest=file_record(source/'prepared'/('sources-'+str(i)+'.json'))['sha256']
            for kind in ('soma','lt_potential'):
                path=source/'figures'/(str(i)+'-'+kind);manifest=load(path/'manifest.json')
                require(manifest['sources_sha256']==digest and len(manifest['figures'])==1,'gallery_batch_source_mismatch')
                def check(value):
                    if isinstance(value,dict):
                        if set(value)>={'name','bytes','sha256'}:
                            relative=Path(value['name']);require(not relative.is_absolute() and '..' not in relative.parts,'gallery_manifest_path_scope')
                            r=file_record(path/relative);require(r['size']==value['bytes'] and r['sha256']==value['sha256'],'gallery_manifest_file_changed')
                        for item in value.values():check(item)
                    elif isinstance(value,list):
                        for item in value:check(item)
                check(manifest)
                main.heartbeat(m['token'],ttl_seconds=ttl);volume.heartbeat(d['token'],ttl_seconds=ttl)
        packed=create({'figures':source/'figures','preparation':source/'prepared','controls':controls},output/'package',
            maximum_files=resources['maximum_files'] if extended else 4000,
            maximum_bytes=resources['gallery_expanded_ceiling_bytes'] if extended else 1024**3,allow_internal_file_aliases=True)
        require(packed['verification']['archive_bytes']<=(resources['maximum_archive_bytes'] if extended else 1024**3-16*1024**2),
            'gallery_publication_archive_ceiling')
        restored=restore(output/'package/result.json',output/'verified-restoration',restore_links=False);published.mkdir();refs={}
        for logical in ['result.json','bundle/bundle.json','bundle/primary.tar.xz']:
            ref=store(output/'package'/logical,ctx);refs[logical]=ref;p=published/(logical+'.archive.json');p.parent.mkdir(parents=True,exist_ok=True)
            write_json_record(p,ref,output_root=published)
        result=dict(kind='dendr_timelearner2_closed_gallery_publication',execution='completed',validity='valid',source_job=source_job,
            observations=count,renderer_invocations=2*count,source_phase=q.get('source_phase','characterisation'),packing=packed,restoration=restored,references=refs,
            manifest_files_and_batch_sources_verified=True,visually_reviewed=False,native_model_calls=0)
        write_json_record(output/'result.json',result,output_root=output);ref=store(output/'result.json',ctx)
        write_json_record(published/'publication.json.archive.json',ref,output_root=published)
        write_json_record(published/'producer-terminal.json.archive.json',store(source/'terminal.json',ctx),output_root=published)
        return ref
    finally:
        if d:volume.release(d['token'],note='Closed gallery retained and restored with byte verification')
        if m:main.release(m['token'],note='Gallery readers and publication closed; no model calls')


if __name__=='__main__':print(json.dumps(publish(*sys.argv[1:])))
