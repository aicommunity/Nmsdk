"""Bounded full read of one retained historical stop; no model operations."""
import hashlib,json,re,sys
from pathlib import Path


def run(controls):
    controls=Path(controls).resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    base=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work');host=Path('/media/user/Data/TimeLearnerRefactor')
    assert sys.platform=='linux' and controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['kind']=='dendr_timelearner2_historical_clock' and q['schema_version']==1
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sys.dont_write_bytecode=True;sdk=base/'sdk/historical-python-support-20261207-a1';sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary');root=ctx.checked()
    source=Path(q['case']['source_path_on_Elder']);require(source.is_relative_to(root/'historical-input-cache'),'historical_clock_source_scope')
    output=base/'readbacks'/q['job_id'];require(not output.exists(),'historical_clock_new_output_required');output.mkdir()
    main=Reservations.open_existing(host/'resource-reservations.sqlite3');volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None;before=source_closure(sdk)
    try:
        lease=main.reserve('dtl2-'+q['job_id'],[dict(path=str(output),access='write'),dict(path=str(source.parent),access='read')],ttl_seconds=3600,
            demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=128*1024**2))
        published=root/'runs'/q['job_id'];disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (root/'objects',published)],ttl_seconds=3600,demands=dict(disk_bytes=64*1024**2))
        record=file_record(source);case=q['case'];require(record['sha256']==case['source_sha256'] and record['size']==case['source_bytes'],'historical_clock_source_changed')
        index=load(resolve(case['source_bundle'],ctx));require(index['members'][case['source_member']]==dict(bytes=record['size'],sha256=record['sha256']),'historical_clock_index_join')
        data=load(source);require(data['model_revision']==case['actual_Train_boundary']['model_revision'],'historical_clock_revision_changed')
        scalars=[];clocks=[];keys={};pattern=re.compile(r'(time|clock|elapsed|budget|seconds|duration|sweep)',re.I)
        skipped={'raw_potential','samples','traces','raw_observation','observations','neuron','model','model_identity','nodes','edges','parameters'}
        def walk(v,path):
            if isinstance(v,dict):
                if 'clock_observation' in v:
                    clocks.append(dict(path=path,clock=v['clock_observation'],context={k:v[k] for k in ('group_id','purpose','reason','budgets','group_state') if k in v}))
                if path.count('/')<=1:keys[path]=list(v)
                for k,x in v.items():
                    if not isinstance(x,(dict,list)) and pattern.search(k):
                        require(len(scalars)<10000,'historical_clock_metadata_ceiling');scalars.append(dict(path=path+'/'+k,value=x))
                    elif k not in skipped:walk(x,path+'/'+k)
            elif isinstance(v,list):
                for i,x in enumerate(v):
                    if isinstance(x,(dict,list)):walk(x,path+'/'+str(i))
        walk(data,'');require(file_record(source)==record,'historical_clock_source_changed_during_read')
        result=dict(kind='dendr_timelearner2_historical_clock',execution='completed',validity='valid',source=record,source_bundle=case['source_bundle'],source_member=case['source_member'],
            model_revision=data['model_revision'],reason=data['reason'],training_outcome=data['training_outcome'],top_level_structure=keys,
            configuration=data['configuration'],time_and_budget_scalars=scalars,group_clocks=clocks,native_model_calls=0,source_unchanged=source_closure(sdk)==before,
            original_Train_kernel_freshly_reattested=False,clock_disambiguation_requires_recorded_limits_and_elapsed_times=True)
        require(result['source_unchanged'],'historical_clock_SDK_changed');raw=(json.dumps(result,indent=2,allow_nan=False)+'\n').encode();require(len(raw)<=8*1024**2,'historical_clock_result_ceiling')
        (output/'result.json').write_bytes(raw);ref=store(output/'result.json',ctx);published.mkdir();write_json_record(published/'result.json.archive.json',ref,output_root=published)
        (output/'terminal.json').write_text(json.dumps(dict(execution='completed',validity='valid',reference=ref,native_model_calls=0))+'\n')
    except BaseException as e:
        (output/'failure.json').write_text(json.dumps(dict(error=repr(e),native_model_calls=0,automatic_retry=False))+'\n');raise
    finally:
        if disk:volume.release(disk['token'],note='Historical clocks retained; no model calls')
        if lease:main.release(lease['token'],note='One full historical source reader closed')

if __name__=='__main__':run(sys.argv[1])
