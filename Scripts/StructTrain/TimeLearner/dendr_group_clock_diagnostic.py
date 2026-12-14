"""Read retained group clocks on M40; never repeat a model operation."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys


def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def run(controls):
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    worker4=q['schema_version']==2
    assert q['kind']=='dendr_timelearner2_closed_group_clock_diagnostic' and q['schema_version'] in (1,2)
    if worker4:assert q['worker_host']=='Worker4' and q['retain_candidate_metadata'] is True
    base=Path('/home/user/dendr-timelearner2') if worker4 else Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
    host=Path('/home/user/Nmsdk-experiments') if worker4 else Path('/media/user/Data/TimeLearnerRefactor');gib=1024**3
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize,store
    from Scripts.StructTrain.TimeLearner.tree_primary_bundle import restore
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    primary=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    ctx=ArchiveContext(primary,'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');ctx.checked()
    end=load(resolve(q['source_terminal'],ctx));science=load(resolve(q['source_result'],ctx))
    require(end['execution']=='completed' and end['validity']=='valid' and
        end['condition_id']==science['condition_id']=='dtl2_classic_span480_c25pf_ns_canonical_b2048_f' and
        end['frequency_hz']==science['frequency_hz']==20000 and science['full_source_join_verified'] and
        end['publication']['packing']['verification']['all_original_bytes_verified'], 'clock_source_not_retained')
    require(shutil.disk_usage(base).free>=(24 if worker4 else 72)*gib and shutil.disk_usage(primary).free>=64*gib+64*1024**2,
        'clock_diagnostic_storage_floor')
    before=source_closure(sdk);output=base/'readbacks'/q['job_id'];require(not output.exists(),'clock_new_output_required');output.mkdir()
    ledger=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    try:
        lease=ledger.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(output,'write'))],ttl_seconds=3600,
            demands=dict(slots=1,memory_bytes=8*gib,disk_bytes=8*gib))
        published=primary/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in
            (primary/'objects',published)],ttl_seconds=3600,demands=dict(disk_bytes=64*1024**2))
        write(output/'reservations.json',dict(worker=lease,primary=disk))
        package=output/'input-package';package.mkdir()
        for logical,ref in end['publication']['references'].items():
            destination=package/logical;destination.parent.mkdir(parents=True,exist_ok=True);materialize(ref,destination,ctx)
        index=load(package/'bundle/bundle.json')
        require(index['members']['controller/result.json']==dict(bytes=q['source_result']['bytes'],sha256=q['source_result']['sha256']),
            'clock_original_result_join')
        restored=output/'restored';restoration=restore(package/'result.json',restored,restore_links=False)
        write(output/'restoration.json',restoration)
        source=restored/'controller/cases/train/native';execution=load(source/'execution.json')
        require('/' not in execution['package_path'],'clock_package_path_scope')
        raw=source/execution['package_path'];record=file_record(raw)
        require(index['members']['controller/cases/train/native/'+raw.name]==dict(bytes=record['size'],sha256=record['sha256']),
            'clock_original_package_join')
        data=load(raw);config=data['configuration']['composite_measurement'];rows=[]
        def walk(value,path):
            if isinstance(value,dict):
                if 'clock_observation' in value:
                    clock=value['clock_observation'];row=dict(path=path,clock=clock)
                    row.update({k:value[k] for k in ('group_id','purpose','group_state','reason','budgets') if k in value})
                    if worker4:
                        row.update({k:value[k] for k in ('logical_request','counters','rejection_reason') if k in value})
                        candidate=value['candidate_binding'];identity=candidate['model_identity'];nodes=identity['model']['nodes']
                        row['candidate_model_revision']=identity['sha256'];row['candidate_node_count']=len(nodes)
                        row['candidate_synaptic_banks']=[dict(path=node['path'],parameters={k:v for k,v in node['parameters'].items()
                            if k in ('NumExcitatorySynapses','NumInhibitorySynapses')}) for node in nodes
                            if 'NumExcitatorySynapses' in node['parameters'] and
                            node['parameters']['NumExcitatorySynapses']['data'].get('value') not in (0,'0')]
                    row['model_elapsed_seconds']=clock['end_model_time']-clock['start_model_time']
                    row['wall_elapsed_seconds']=clock['end_wall_time']-clock['start_wall_time']
                    require(min(row['model_elapsed_seconds'],row['wall_elapsed_seconds'])>=0,'clock_order_invalid');rows.append(row)
                for key,item in value.items():
                    if key not in ('raw_potential','samples','traces','raw_observation','observations','neuron'):
                        walk(item,path+'/'+key)
            elif isinstance(value,list):
                for number,item in enumerate(value):
                    if isinstance(item,(dict,list)):walk(item,path+'/'+str(number))
        walk(data['historical_state']['measurement_archive'],'historical_state/measurement_archive')
        require(rows,'clock_actual_group_observations_missing')
        rows.sort(key=lambda r:r['clock']['end_wall_time']);wall=config['maximum_group_wall_seconds'];model=config['maximum_group_model_seconds']
        result=dict(kind='dendr_timelearner2_actual_group_clock_diagnostic',schema_version=1,
            source_terminal=q['source_terminal'],source_result=q['source_result'],original_package=record,
            native_stop_reason=data['reason'],native_training_outcome=data['training_outcome'],
            configured_group_wall_seconds=wall,configured_group_model_seconds=model,
            groups=len(rows),group_clocks=rows,
            recorded_wall_limit_crossed=any(r['wall_elapsed_seconds']>=wall for r in rows),
            recorded_model_limit_crossed=any(r['model_elapsed_seconds']>=model for r in rows),
            last_group=rows[-1],native_training_windows=science['native_training_windows'],
            original_Train_wall_seconds=next(r['wall_seconds'] for r in end['native_resources'] if r['phase']=='train'),
            source_restoration=restoration,native_operations_repeated=0,scientific_trains=0,scientific_verdict=None)
        require(source_closure(sdk)==before,'clock_diagnostic_SDK_changed')
        write(output/'result.json',result);reference=store(output/'result.json',ctx);published.mkdir()
        write_json_record(published/'result.json.archive.json',reference,output_root=published)
        write(output/'terminal.json',dict(execution='completed',validity='valid',result=reference,
            native_operations_repeated=0,scientific_trains=0,source_unchanged=True,scientific_verdict=None))
    except BaseException as e:
        write(output/'failure.json',dict(error=repr(e),traceback=__import__('traceback').format_exc(),automatic_native_retry=False));raise
    finally:
        if disk:volume.release(disk['token'],note='Retained group clocks read without any model operation')
        if lease:ledger.release(lease['token'],note='Closed source restored and original clocks extracted')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('controls',type=Path);a=p.parse_args();run(a.controls)
