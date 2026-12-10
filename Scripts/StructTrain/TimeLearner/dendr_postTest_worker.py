"""Finite Linux publisher for the already completed 160-model comparison."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys


def run(controls):
    sys.dont_write_bytecode=True;controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    assert sys.platform=='linux' and q['kind']=='dendr_timelearner2_postTest_acceptance_request' and q['schema_version']==1
    layouts={'Elder':('/home/user/dendr-timelearner2','/home/user/timelearner-refactor','elder-console-20261207-a1',16),
        'M40':('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work','/media/user/Data/TimeLearnerRefactor','historical-python-support-20261207-a1',64),
        'Worker4':('/home/user/dendr-timelearner2','/home/user/Nmsdk-experiments','historical-python-support-20261207-a1',16)}
    base_text,host_text,sdk_id,floor=layouts[q['worker_host']];base=Path(base_text);host=Path(host_text);sdk=base/'sdk'/sdk_id
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/dendr-timelearner2-'+q['job_id']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    for n,sha in q['files'].items():assert hashlib.sha256((controls/n).read_bytes()).hexdigest()==sha
    sys.path.insert(0,str(sdk));import Scripts.StructTrain.TimeLearner as namespace
    for n in ('dendr_variant_selection','dendr_evaluation_lock','dendr_condition_requests','dendr_postTest_acceptance'):
        full='Scripts.StructTrain.TimeLearner.'+n;spec=importlib.util.spec_from_file_location(full,controls/(n+'.py'))
        module=importlib.util.module_from_spec(spec);sys.modules[full]=module;spec.loader.exec_module(module);setattr(namespace,n,module)
    from Scripts.StructTrain.TimeLearner.dendr_condition_requests import load_matrix
    from Scripts.StructTrain.TimeLearner.dendr_postTest_acceptance import publish
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_evidence import require
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary')
    root=ctx.checked();G=1024**3;M=1024**2
    require(len(q['Test_job_ids'])==160 and len(set(q['Test_job_ids']))==160,'postTest_worker_exact_160_Test_jobs_required')
    require(shutil.disk_usage(base).free>=floor*G+128*M and shutil.disk_usage(root).free>=64*G+128*M,'postTest_worker_disk_floor')
    memory=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    require(memory>=9*G,'postTest_worker_actual_memory_floor')
    output=base/'readbacks'/q['job_id'];output.mkdir();published=root/'runs'/q['job_id'];before=source_closure(sdk)
    main=Reservations.open_existing(host/'resource-reservations.sqlite3');volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    lease=disk=None
    try:
        lease=main.reserve('dtl2-'+q['job_id'],[dict(path=str(output),access='write'),dict(path=str(sdk),access='read')],
            ttl_seconds=21600,demands=dict(slots=1,memory_bytes=8*G,disk_bytes=128*M))
        seals=root/'runs/study-control/postTest-decisions'
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (root/'objects',published,seals)],
            ttl_seconds=21600,demands=dict(disk_bytes=128*M))
        ref=publish(ctx,load_matrix(sdk),q['preTest_lock'],q['variant_proposal'],q['Test_job_ids'],output/'decision.json',main,lease)
        require(source_closure(sdk)==before,'postTest_worker_SDK_changed');published.mkdir()
        write_json_record(published/'decision.json.archive.json',ref,output_root=published)
        write_json_record(output/'terminal.json',dict(execution='completed',validity='valid',reference=ref,
            source_unchanged=True,source_closure=before,native_model_calls=0,new_physical_windows=0),output_root=output)
    except BaseException as e:
        write_json_record(output/'failure.json',dict(error=repr(e),native_model_calls=0,automatic_retry=False),output_root=output);raise
    finally:
        if disk:volume.release(disk['token'],note='Source-bound post-Test decision retained; no models or variant reselection')
        if lease:main.release(lease['token'],note='All 160 comparison result readers closed')


if __name__=='__main__':run(sys.argv[1])
