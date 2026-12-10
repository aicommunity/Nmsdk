"""Finite server-side readiness or complete pre-Test lock; never run a model."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def run(controls):
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert sys.platform=='linux' and q['kind']=='dendr_timelearner2_global_lock_worker' and q['schema_version']==1
    assert q['mode'] in ('inspect','publish')
    layouts={'Elder':('/home/user/dendr-timelearner2','/home/user/timelearner-refactor','elder-console-20261207-a1',16),
        'M40':('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work','/media/user/Data/TimeLearnerRefactor','historical-python-support-20261207-a1',64)}
    assert q['worker_host'] in layouts
    base_text,host_text,sdk_id,floor=layouts[q['worker_host']];base=Path(base_text);host=Path(host_text)
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    for name,sha in q['files'].items():assert hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha
    sys.dont_write_bytecode=True;sdk=base/'sdk'/sdk_id;sys.path.insert(0,str(sdk))
    import Scripts.StructTrain.TimeLearner as namespace
    for name in ('dendr_variant_selection','dendr_evaluation_lock','dendr_global_lock_readiness'):
        full='Scripts.StructTrain.TimeLearner.'+name
        spec=importlib.util.spec_from_file_location(full,controls/(name+'.py'));value=importlib.util.module_from_spec(spec)
        sys.modules[full]=value;spec.loader.exec_module(value);setattr(namespace,name,value)
    from Scripts.StructTrain.TimeLearner import dendr_global_lock_readiness as gate
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    context=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['storage_id'],'primary');primary=context.checked()
    import shutil
    require(shutil.disk_usage(base).free>=floor*1024**3+128*1024**2,'global_lock_local_disk_floor')
    require(shutil.disk_usage(primary).free>=64*1024**3+128*1024**2,'global_lock_primary_disk_floor')
    output=base/'readbacks'/q['job_id'];require(not output.exists(),'global_lock_worker_new_attempt_required');output.mkdir()
    main=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    before=source_closure(sdk)
    try:
        lease=main.reserve('dtl2-'+q['job_id'],[dict(path=str(output),access='write'),dict(path=str(sdk),access='read')],
            ttl_seconds=21600,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=128*1024**2))
        published=primary/'runs'/q['job_id'];seals=primary/'runs/study-control/preTest-locks'
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (primary/'objects',published,seals)],
            ttl_seconds=21600,demands=dict(disk_bytes=128*1024**2))
        prefix=sdk/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/method-matrix-source-v1'
        index=load(prefix/'index.json');matrix=[]
        for identity,record in sorted(index['conditions'].items()):
            require(record['path']==identity+'.json','global_lock_matrix_path_changed')
            raw=(prefix/record['path']).read_bytes()
            require(len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256'],
                'global_lock_matrix_source_changed');row=json.loads(raw);require(row['id']==identity,'global_lock_matrix_id_changed');matrix.append(row)
        result=gate.inspect(context,matrix,q['Cal_job_ids'])
        publication=None
        if q['mode']=='publish':publication=gate.publish_guarded(context,matrix,q['Cal_job_ids'],output,q['campaign'],main,lease)
        require(source_closure(sdk)==before,'global_lock_worker_SDK_changed')
        result.update(execution='completed',validity='valid',mode=q['mode'],source_unchanged=True,
            owned_Main_memory_bytes=main.owned_lease(lease['token'])['demands']['memory_bytes'],
            source_closure=before,publication=publication)
        result['global_lock_published']=publication is not None
        result['full_scientific_source_joins_performed']=publication is not None
        (output/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        ref=store(output/'result.json',context);published.mkdir()
        write_json_record(published/'readiness.json.archive.json',ref,output_root=published)
        (output/'terminal.json').write_text(json.dumps(dict(execution='completed',validity='valid',reference=ref,
            native_model_calls=0,mode=q['mode'],global_lock_published=publication is not None))+'\n')
    except BaseException as error:
        (output/'failure.json').write_text(json.dumps(dict(error=repr(error),native_model_calls=0,automatic_retry=False))+'\n')
        raise
    finally:
        if disk:volume.release(disk['token'],note='Readiness or immutable global lock retained; no model calls')
        if lease:main.release(lease['token'],note='Pre-Test readers closed; SDK unchanged')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('controls',type=Path);run(p.parse_args().controls)
