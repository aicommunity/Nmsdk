"""Independent full restoration,32-case rescoring and Soma/LT gallery on Data2.

No Native is launched. Only derived cache files are created; source archive,
source outcomes and original process ownership remain unchanged.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import sys
import threading
import traceback
import _thread


def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
    if not value:raise ValueError(reason)
def write(p,v):
    from .generated_metadata import write_json_record
    p=Path(p);write_json_record(p,v,output_root=p.parent)


def run(request):
    request=Path(request).resolve(strict=True);C=request.parent;q=load(request);B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id']
    require(sys.platform=='linux' and B==Path('/media/user/Data/TimeLearnerRefactor') and C==B/'requests'/q['job_id'] and
        A.is_relative_to(B) and not O.exists() and q['kind']=='timelearner_Data2_closed32_independent_gallery' and q['schema_version']in(1,2),
        'data2_gallery_owned_scope')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,ALIAS_ADAPTER
    from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
    from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
    from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
    require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'data2_gallery_worker_changed')
    data=_data_root(q['data_root']);nas=Path(q['archive_root']);cache=data/'cache'/q['job_id']
    require(not cache.exists() and q['memory_bytes']==4*1024**3 and q['maximum_local_bytes']==32*1024**2 and
        q['maximum_cache_bytes']==16*1024**3 and q['maximum_gallery_bytes']==4*1024**3,'data2_gallery_finite_limits')
    O.mkdir();log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]))
    before=_source_snapshot(A,q['actor_commit']);lease=data_lease=None;done=threading.Event();errors=[];thread=None
    main=Reservations.open_existing(B/'resource-reservations.sqlite3')
    pool=Reservations(B/'Data2-gallery-io-20261201.sqlite3',capacity=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_bytes']))
    volume=Reservations(B/'Data2-gallery-volume-20261201.sqlite3',capacity=dict(disk_bytes=q['maximum_cache_bytes']),disk_root=data)
    previous=os.environ.get('NMSDK_STRUCTTRAIN_DATA_ROOT');os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']=str(data)
    def guard():
        require(not errors and not(C/'cancel.request').exists(),'data2_gallery_cancel_or_guard_failure')
        state=main.inspect();require(state['reserved']['memory_bytes']+q['memory_bytes']<=state['capacity']['memory_bytes'] and
            state['reserved']['disk_bytes']+q['maximum_local_bytes']<=state['capacity']['disk_bytes'],'data2_gallery_combined_budget')
        require(shutil.disk_usage(B).free>=8*1024**3 and shutil.disk_usage(data).free>=64*1024**3 and
            _allocated_output_bytes(O)<=q['maximum_local_bytes'] and
            (not cache.exists()or _allocated_output_bytes(cache)<=q['maximum_cache_bytes']), 'data2_gallery_disk_bounds')
    try:
        guard();require(shutil.disk_usage(B).free>=8*1024**3+q['maximum_local_bytes'] and
            shutil.disk_usage(data).free>=64*1024**3+q['maximum_cache_bytes'],'data2_gallery_disk_admission')
        lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(O,'write')]],
            ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_bytes']))
        reused=q.get('reused_restoration')
        require((q['schema_version']==1 and reused is None)or(q['schema_version']==2 and type(reused)is dict),
            'data2_gallery_reuse_schema')
        volume_resources=[dict(path=str(cache),access='write')]
        if reused is not None:
            old=Path(reused['cache']);require(old.parent==data/'cache' and old!=cache and old.resolve(strict=True)==old,
                'data2_gallery_reuse_owned_cache');volume_resources.append(dict(path=str(old),access='read'))
        data_lease=volume.reserve(q['job_id'],volume_resources,ttl_seconds=1200,
            demands=dict(disk_bytes=q['maximum_cache_bytes']))
        write(O/'reservations.json',dict(local=lease,data=data_lease))
        def watch():
            while not done.wait(5):
                try:pool.heartbeat(lease['token'],ttl_seconds=1200);volume.heartbeat(data_lease['token'],ttl_seconds=1200);guard()
                except BaseException as e:errors.append(str(e));_thread.interrupt_main();return
        thread=threading.Thread(target=watch,daemon=True);thread.start();cache.mkdir()
        catalogue_path=resolve(q['catalogue'],nas);catalogue=load(catalogue_path)
        require(catalogue['kind']=='timelearner_closed_frozen_cadence_primary' and catalogue['schema_version']==2 and
            catalogue['complete_conditions']==len(catalogue['rows'])==32 and catalogue['complete_observations']==256,
            'data2_gallery_complete_catalogue')
        package=cache/'package';package.mkdir()
        for name in ['primary.tar.xz','bundle.json']:
            reference=catalogue['objects'][name];resolve(reference,data_root=data)
            write(package/(name+'.archive.json'),reference)
        bundle=load(resolve(catalogue['objects']['bundle.json'],data_root=data))
        require(bundle['expanded_bytes']+q['maximum_gallery_bytes']<=q['maximum_cache_bytes'], 'data2_gallery_restore_allowance')
        restored=cache/'restored'
        if reused is None:
            restoration=restore_native_bundle(package/'bundle.json',restored,compatibility=ALIAS_ADAPTER)
        else:
            require(file_record(Path(reused['proof']['path']))==reused['proof'] and
                file_record(Path(reused['request']['path']))==reused['request'],'data2_gallery_reuse_proof_changed')
            old_request=load(reused['request']['path']);restoration=load(reused['proof']['path']);restored=old/'restored'
            require(old_request['catalogue']==q['catalogue'] and old.name==old_request['job_id'] and
                restoration['archive_sha256']==bundle['archive_sha256'] and
                restoration['archive_members_verified']==len(bundle['members']) and
                restoration['compatibility']==ALIAS_ADAPTER and restoration['source_archive_modified']is False,
                'data2_gallery_reuse_archive_identity')
            omitted={row['omitted_alias']:row for row in restoration['omitted_redundant_aliases']}
            require(len(omitted)==len(restoration['omitted_redundant_aliases']),'data2_gallery_reuse_duplicate_alias')
            for name,expected in bundle['members'].items():
                p=restored/name
                if name in omitted:
                    require(not p.exists() and {k:omitted[name][k]for k in ['bytes','sha256']}==expected,
                        'data2_gallery_reuse_omitted_alias_changed');continue
                require(p.is_file() and not p.is_symlink() and p.resolve(strict=True).is_relative_to(restored),
                    'data2_gallery_reuse_member_missing_or_alias')
                actual=file_record(p);require(dict(bytes=actual['size'],sha256=actual['sha256'])==expected,
                    'data2_gallery_reuse_member_digest_changed')
            require({p.relative_to(restored).as_posix()for p in restored.rglob('*')if p.is_file()}==set(bundle['members'])-set(omitted),
                'data2_gallery_reuse_namespace_changed')
            write(O/'restoration-reuse.json',dict(original_proof=reused['proof'],all_retained_members_rehashed=True,
                source_archive_reextracted=False,original_failure_retained=True,new_Native_calls=0))
        require(restoration['archive_members_verified']==catalogue['logical_members'],'data2_gallery_member_count')
        write(O/'restoration.json',restoration);guard();cases=[]
        for row in catalogue['rows']:
            phase=row['phase'];require(phase.replace('-','').isalnum() and len(phase)<60,'data2_gallery_phase_scope')
            cases.append(dict(id=phase,scale_group='branch-rs-quarter',title_mode='pattern',
                native_directory=str(restored/'cadence'/phase/'run/native'),bundle=file_record(resolve(catalogue['objects']['bundle.json'],data_root=data)),
                primary=catalogue['objects']['primary.tar.xz'],primary_member_prefix='cadence/'+phase+'/run/native',
                source_catalog=dict(relative_path=q['catalogue_relative_path'],bytes=q['catalogue']['bytes'],sha256=q['catalogue']['sha256']),
                context_title='Branch · Rs · '+phase))
        write(cache/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases))
        preparation=prepare(cache/'gallery-plan.json',cache/'prepared');timings=[]
        for row in catalogue['rows']:
            phase=row['phase'];audit=load(cache/'prepared/audits'/(phase+'.json'));counts=audit['metrics']['pooled_counts']
            require({k:counts[k]for k in ['TP','FP','FN','TN']}=={k:row['counts'][k]for k in ['TP','FP','FN','TN']},
                'data2_gallery_recomputed_counts_differ:'+phase)
            N=restored/'cadence'/phase/'run/native';spec,observations=load_physical_model_data_evaluation(N/'evaluation.json')
            timings.append(dict(phase=phase,counts=counts,timing=summarize_trial_timing(spec,observations,audit['metrics'])))
        require(preparation['observations']==256 and len(timings)==32,'data2_gallery_complete_reanalysis')
        write(O/'independent-reader.json',dict(execution='completed',all_logical_members_verified=catalogue['logical_members'],
            all32_counts_match=True,observations=256,cases=timings,source_native_ownership_reattested=False,
            original_training_outcome=catalogue['source_training_outcome'],new_Native_calls=0,scientific_verdict=None))
        from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
        soma=render(cache/'prepared/sources.json',cache/'soma-figures',matplotlib_libs=Path(q['plotting_site']),channel_source='soma')
        guard();lt=render(cache/'prepared/sources.json',cache/'LT-figures',matplotlib_libs=Path(q['plotting_site']),
            channel_source='lt_potential',decision_thresholds={'branch-rs-quarter':catalogue['rows'][0]['threshold']})
        guard();require(_source_snapshot(A,q['actor_commit'])==before,'data2_gallery_actor_changed')
        write(O/'terminal.json',dict(execution='completed',independent_primary_readback=True,observations=256,
            soma_figures=len(soma['figures']),LT_figures=len(lt['figures']),cache=str(cache),catalogue=q['catalogue'],
            original_training_outcome=catalogue['source_training_outcome'],all32_counts_match=True,
            visually_reviewed=False,new_Native_calls=0,scientific_verdict=None))
    except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),monitor_errors=errors,new_Native_calls=0));raise
    finally:
        done.set()
        if thread is not None:thread.join(timeout=10)
        if previous is None:os.environ.pop('NMSDK_STRUCTTRAIN_DATA_ROOT',None)
        else:os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']=previous
        if data_lease is not None:volume.release(data_lease['token'],note='Only derived reader/gallery cache retained; source objects unchanged.')
        if lease is not None:pool.release(lease['token'],note='Independent reader and renderer closed; no Native launched.')


if __name__=='__main__':
    sys.dont_write_bytecode=True
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('request',type=Path);run(parser.parse_args().request)
