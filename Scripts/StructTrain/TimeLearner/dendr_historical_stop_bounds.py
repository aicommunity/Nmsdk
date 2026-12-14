"""Read eight original stop states on Elder; no models and no state edits."""
import gc
import json
from pathlib import Path
import sys


def run(controls):
    sys.dont_write_bytecode=True
    base=Path('/home/user/dendr-timelearner2');host=Path('/home/user/timelearner-refactor')
    controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    assert sys.platform=='linux' and controls.parent==base/'controls'
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    sys.path.insert(0,str(base/'sdk/elder-console-20261207-a1'))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    import hashlib
    require(hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256'],'stop_reader_worker_changed')
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary')
    root=ctx.checked();output=base/'readbacks'/q['job_id'];output.mkdir()
    main=Reservations.open_existing(host/'resource-reservations.sqlite3');volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    lease=disk=None
    def write(name,value):write_json_record(output/name,value,output_root=output)
    try:
        lease=main.reserve('dtl2-'+q['job_id'],[dict(path=str(output),access='write')],ttl_seconds=1800,
            demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=128*1024**2))
        published=root/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (root/'objects',published)],
            ttl_seconds=1800,demands=dict(disk_bytes=64*1024**2))
        rows=[]
        for case in q['cases']:
            source=Path(case['source_path_on_Elder']);record=file_record(source)
            require(record['sha256']==case['source_sha256'] and record['size']==case['source_bytes'],'stop_reader_source_mismatch')
            bundle=load(resolve(case['source_bundle'],ctx))
            require(bundle['members'][case['source_member']]==dict(bytes=record['size'],sha256=record['sha256']),'stop_reader_bundle_join')
            data=load(source);require(data['model_revision']==case['actual_Train_boundary']['model_revision'],'stop_reader_revision')
            search=data['configuration']['search'];bounds=search['bounds'];parameters=data['trained_inputs'];comparisons=[]
            for i,(p,b) in enumerate(zip(parameters,bounds)):
                for field in ('length','resistance','synapses'):
                    low=b['minimum_'+field];high=b['maximum_'+field];value=p[field]
                    comparisons.append(dict(input_index=i,parameter=field,value=value,minimum=low,maximum=high,
                        within_bounds=low<=value<=high,at_lower=value==low,at_upper=value==high,fixed=low==high))
            event=data.get('terminal_event') or {}
            rows.append(dict(topology=case['topology'],normalization=case['normalization'],receiver_capacity_pf=case['receiver_capacity_pf'],
                source=record,training_outcome=data['training_outcome'],reason=data['reason'],model_epoch=data['model_epoch'],
                model_revision=data['model_revision'],search=search,actual_parameters=parameters,bound_comparisons=comparisons,
                terminal={k:v for k,v in event.items() if k in ('reason','status','stopped_reason','stopped_outcome','search_terminal_epoch','actual_model_epoch','fresh_all_input_verification','wall_seconds')},
                original_certificate_present=data.get('certificate') is not None))
            require(file_record(source)==record,'stop_reader_source_changed');del data;gc.collect()
            main.heartbeat(lease['token'],ttl_seconds=1800);volume.heartbeat(disk['token'],ttl_seconds=1800)
        result=dict(kind='dendr_timelearner2_historical_stop_bounds',schema_version=1,cases=rows,
            execution='completed',validity='valid',native_model_calls=0,recognition_models_changed=False,
            original_Train_kernel_freshly_reattested=False,scientific_verdict=None)
        write('result.json',result);ref=store(output/'result.json',ctx);published.mkdir()
        write_json_record(published/'result.json.archive.json',ref,output_root=published)
        write('terminal.json',dict(execution='completed',validity='valid',reference=ref,native_model_calls=0))
    finally:
        if disk:volume.release(disk['token'],note='Original eight stop contexts retained without model calls')
        if lease:main.release(lease['token'],note='Eight full original readers closed')


if __name__=='__main__':run(sys.argv[1])
