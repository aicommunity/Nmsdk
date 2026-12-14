"""Read retained Classic/Rs 250pF stop context; no training or Native call."""
import argparse
import gc
import hashlib
import json
from pathlib import Path
import sys
import traceback

TRACKED_BANKS=('$.Dendrite1_241','$.Dendrite2_201','$.Dendrite3_120','$.Dendrite3_121','$.Dendrite4_1')

def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def compact(value,depth=7):
    if isinstance(value,str):return value if len(value)<=4096 else {'omitted_text_characters':len(value)}
    if isinstance(value,list):
        if depth<=0:return {'array_length':len(value)}
        if len(value)>128:return dict(array_length=len(value),first=compact(value[0],depth-1),last=compact(value[-1],depth-1))
        return [compact(v,depth-1) for v in value]
    if not isinstance(value,dict):return value
    if depth<=0:return {'object_keys':list(value)}
    result={}
    for k,v in value.items():
        if k in ('samples','class_definitions','configuration_text','measurement_archive'):
            result[k]={'retained_in_original_source':True,'type':type(v).__name__,'length':len(v)}
        elif k=='nodes' and isinstance(v,list):
            tracked=[n for n in v if n.get('path') in TRACKED_BANKS or
                n.get('path') in tuple(path+'.ExcSynapse1' for path in TRACKED_BANKS)]
            result[k]=dict(node_count=len(v),tracked_nodes=compact(tracked,7))
        elif k=='bindings' and isinstance(v,list):
            tracked=[b for b in v if any(str(b.get('source','')).startswith(path+'.') or
                str(b.get('target','')).startswith(path+'.') for path in TRACKED_BANKS)]
            result[k]=dict(binding_count=len(v),tracked_bindings=compact(tracked,3))
        else:result[k]=compact(v,depth-1)
    return result


def run(controls):
    base=Path('/home/user/dendr-timelearner2');host=Path('/home/user/Nmsdk-experiments')
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert q['kind']=='dendr_timelearner2_historical_terminal_inventory' and q['schema_version']==1
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    primary=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    ctx=ArchiveContext(primary,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');ctx.checked()
    cached=primary/'historical-input-cache/historical-classic-rs-20261207-a1'
    source=cached/'source/source-0/tau_h0_cquarter/train/native/train_stopped_state.json'
    before=source_closure(sdk);output=base/'readbacks'/q['job_id'];require(not output.exists(),'terminal_inventory_new_attempt_required');output.mkdir()
    registry=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    try:
        lease=registry.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(output,'write'))],ttl_seconds=1800,
            demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=1024**3))
        published=primary/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((cached,'read'),(primary/'objects','write'),(published,'write'))],ttl_seconds=1800,
            demands=dict(disk_bytes=64*1024**2))
        write(output/'reservations.json',dict(worker=lease,primary=disk))
        record=file_record(source)
        require(record['size']==1085853098 and record['sha256']=='3a93c05a5bf146eed8b28913cdd2ce1d7dffec955c5b3a0792f5b8fe27c7551b',
            'terminal_inventory_wrong_original_source')
        data=load(source)
        require(data['kind']=='timelearner_stopped_state' and data['schema_version']==8 and
            data['model_revision']=='06123438ecd7c626c32fb89fdb5d59fe65beae8815fcf1c5a2c085ed4b6a2a11',
            'terminal_inventory_wrong_historical_state')
        inventory=compact(data);del data;gc.collect()
        raw=(json.dumps(inventory,indent=2,allow_nan=False)+'\n').encode()
        require(len(raw)<=4*1024**2,'terminal_inventory_compact_output_limit')
        (output/'inventory.json').write_bytes(raw)
        require(file_record(source)==record and source_closure(sdk)==before,'terminal_inventory_source_changed')
        reference=store(output/'inventory.json',ctx)
        result=dict(kind='dendr_timelearner2_historical_terminal_inventory_result',schema_version=1,
            execution='completed',validity='valid',source=record,inventory=reference,
            full_source_semantic_audit_repeated=False,original_Native_kernel_freshly_reattested=False,
            source_unchanged=True,recognition_model_changed=False,native_model_calls=0,scientific_trains=0,scientific_verdict=None)
        write(output/'result.json',result);result_ref=store(output/'result.json',ctx)
        published.mkdir();write_json_record(published/'inventory.json.archive.json',reference,output_root=published)
        write_json_record(published/'result.json.archive.json',result_ref,output_root=published)
        write(output/'terminal.json',dict(**result,reference=result_ref))
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),native_model_calls=0,
            scientific_trains=0,automatic_retry=False,scientific_verdict=None));raise
    finally:
        if disk:volume.release(disk['token'],note='Retained original stop context read without Native or model changes')
        if lease:registry.release(lease['token'],note='One historical terminal inventory reader closed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path);run(parser.parse_args().controls)
