"""Independent finite cadence/order rescoring and Soma/LT gallery on Data2.

No Native is launched. Only derived cache files are created; source archive,
source outcomes and original process ownership remain unchanged.
"""
from pathlib import Path
import argparse
import json
import math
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


def validate_gallery_budget(request):
    """Keep old fixed limits; split-volume jobs may declare smaller ceilings.

    Actual expanded archive bytes plus the gallery allowance are checked
    before restoration. Smaller ceilings never lower either disk floor.
    """
    values=[request.get(k)for k in ('memory_bytes','maximum_local_bytes',
        'maximum_cache_bytes','maximum_gallery_bytes')]
    require(all(type(v)is int for v in values),'data2_gallery_integer_limits')
    memory,metadata,cache,gallery=values
    require(memory==4*1024**3 and gallery==4*1024**3,'data2_gallery_finite_limits')
    if request['schema_version']==4:
        require(8*1024**2<=metadata<=32*1024**2 and
            gallery<cache<=16*1024**3,'data2_gallery_split_volume_limits')
    else:
        require(metadata==32*1024**2 and cache==16*1024**3,'data2_gallery_finite_limits')


def catalogue_cases(catalogue):
    kind=catalogue['kind']
    require(kind in ('timelearner_closed_frozen_cadence_primary','timelearner_closed_frozen_orders_primary') and
        type(catalogue['schema_version'])is int and catalogue['schema_version']==2,'data2_gallery_catalogue_schema')
    expected=32 if kind=='timelearner_closed_frozen_cadence_primary'else 16
    rows=catalogue['rows']
    require(catalogue['complete_conditions']==len(rows)==expected and catalogue['complete_observations']==8*expected,
        'data2_gallery_complete_catalogue')
    revision=catalogue['model_revision']
    require(type(revision)is str and len(revision)==64 and all(c in '0123456789abcdef'for c in revision),
        'data2_gallery_model_revision')
    threshold=rows[0]['threshold']
    require(type(threshold)in (int,float) and math.isfinite(threshold),'data2_gallery_threshold')
    result=[]
    for row in rows:
        phase=row['phase']if expected==32 else row['case_id']
        require(type(phase)is str and phase.replace('-','').isalnum() and len(phase)<60,'data2_gallery_phase_scope')
        prefix=row.get('native_member_prefix','cadence/'+phase+'/run/native')
        require(row['model_revision']==revision and type(row['threshold'])in (int,float) and
            row['threshold']==threshold,'data2_gallery_frozen_model_or_threshold_changed')
        allowed_prefixes=('cadence/'+phase+'/run/native','reused-original/'+phase+'/run/native')
        # Schema-3 archive production puts the declared separate calculation
        # directory under native-output. Cyclic32 retains its earlier layout.
        if expected==16:allowed_prefixes+=('native-output/'+phase+'/run/native',)
        require(prefix in allowed_prefixes and
            (expected==32 or 'native_member_prefix'in row),'data2_gallery_native_member_binding')
        result.append(dict(row,phase=phase,native_member_prefix=prefix))
    require(len({r['phase']for r in result})==expected,'data2_gallery_duplicate_case')
    if expected==16:
        require({r['phase']for r in result}=={p+'-'+str(i)for p in ('reset','preserve')for i in range(8)},
            'data2_gallery_balanced_case_set')
    return result


def model_presentation(model):
    """Use the declared actual model; never infer a family from a job name."""
    profile=model['configuration']['model']
    require(type(profile['branch'])is bool and profile['normalization']in ('N0','N1'),
        'data2_gallery_model_presentation_profile')
    revision=model['model_revision']
    require(type(revision)is str and len(revision)==64 and all(c in '0123456789abcdef'for c in revision),
        'data2_gallery_model_presentation_revision')
    return ('model-'+revision[:16], 'Branch'if profile['branch']else 'Classic',
        'Ns'if profile['normalization']=='N0'else 'Rs')


def restoration_policy(request):
    """Keep legacy pruning explicit; recovered archives can retain every byte."""
    from .portable_primary import ALIAS_ADAPTER,RETAIN_ALIASES
    version=request.get('schema_version')
    require(type(version)is int and version in (1,2,3,4),'data2_gallery_request_schema')
    if version in (1,2):
        require('restoration_compatibility'not in request,'data2_gallery_legacy_restoration_override')
        return ALIAS_ADAPTER
    policy=request.get('restoration_compatibility')
    require(type(policy)is str and policy in (ALIAS_ADAPTER,RETAIN_ALIASES),
        'data2_gallery_explicit_restoration_policy')
    require(request.get('reused_restoration')is None,'data2_gallery_explicit_policy_requires_fresh_restore')
    return policy


def run(request):
    request=Path(request).resolve(strict=True);C=request.parent;q=load(request);B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id']
    require(sys.platform=='linux' and B==Path('/media/user/Data/TimeLearnerRefactor') and C==B/'requests'/q['job_id'] and
        A.is_relative_to(B) and not O.exists() and q['kind']in ('timelearner_Data2_closed32_independent_gallery',
            'timelearner_Data2_closed_orders_independent_gallery') and q['schema_version']in(1,2,3,4),
        'data2_gallery_owned_scope')
    restoration_mode=restoration_policy(q)
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
    from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
    from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
    from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
    require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'data2_gallery_worker_changed')
    data=_data_root(q['data_root']);nas=Path(q['archive_root']);local_cache=q['schema_version']==4
    output_budget=None
    if local_cache:
        from Scripts.StructTrain.TimeLearner.parallel_output_budget import ParallelOutputBudget
        output_budget=ParallelOutputBudget(q,B);cache=output_budget.output
        require(q['maximum_output_bytes']==q['maximum_cache_bytes'] and
            q['controller_disk_bytes']==q['maximum_local_bytes'] and
            q['minimum_controller_free_bytes']>=8*1024**3 and
            q['minimum_output_free_bytes']>=32*1024**3,'data2_gallery_local_volume_limits')
    else:cache=data/'cache'/q['job_id']
    validate_gallery_budget(q)
    require(not cache.exists(),'data2_gallery_fresh_cache_required')
    O.mkdir();log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],
        executable=str(Path(sys.executable).resolve(strict=True))))
    before=_source_snapshot(A,q['actor_commit']);lease=data_lease=None;done=threading.Event();errors=[];thread=None
    main=Reservations.open_existing(B/'resource-reservations.sqlite3')
    pool=main if local_cache else Reservations(B/'Data2-gallery-io-20261201.sqlite3',capacity=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_bytes']))
    volume=None if local_cache else Reservations(B/'Data2-gallery-volume-20261201.sqlite3',capacity=dict(disk_bytes=q['maximum_cache_bytes']),disk_root=data)
    previous=os.environ.get('NMSDK_STRUCTTRAIN_DATA_ROOT');os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']=str(data)
    def guard():
        require(not errors and not(C/'cancel.request').exists(),'data2_gallery_cancel_or_guard_failure')
        if local_cache:
            if cache.exists():output_budget.guard()
            else:output_budget.admit()
        else:
            state=main.inspect();require(state['reserved']['memory_bytes']+q['memory_bytes']<=state['capacity']['memory_bytes'] and
                state['reserved']['disk_bytes']+q['maximum_local_bytes']<=state['capacity']['disk_bytes'],'data2_gallery_combined_budget')
        require(shutil.disk_usage(B).free>=8*1024**3 and shutil.disk_usage(data).free>=64*1024**3 and
            _allocated_output_bytes(O)<=q['maximum_local_bytes'] and
            (not cache.exists()or _allocated_output_bytes(cache)<=q['maximum_cache_bytes']), 'data2_gallery_disk_bounds')
    try:
        guard()
        if local_cache:output_budget.admit()
        else:require(shutil.disk_usage(B).free>=8*1024**3+q['maximum_local_bytes'] and
            shutil.disk_usage(data).free>=64*1024**3+q['maximum_cache_bytes'],'data2_gallery_disk_admission')
        lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(O,'write')]],
            ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_bytes']))
        reused=q.get('reused_restoration')
        require((q['schema_version']in(1,3,4) and reused is None)or(q['schema_version']==2 and type(reused)is dict),
            'data2_gallery_reuse_schema')
        volume_resources=[dict(path=str(cache),access='write')]
        if reused is not None:
            old=Path(reused['cache']);require(old.parent==data/'cache' and old!=cache and old.resolve(strict=True)==old,
                'data2_gallery_reuse_owned_cache');volume_resources.append(dict(path=str(old),access='read'))
        if local_cache:output_budget.reserve_volume()
        else:data_lease=volume.reserve(q['job_id'],volume_resources,ttl_seconds=1200,
            demands=dict(disk_bytes=q['maximum_cache_bytes']))
        write(O/'reservations.json',dict(local=lease,data=data_lease,
            local_output=output_budget.lease if local_cache else None))
        def watch():
            while not done.wait(5):
                try:
                    pool.heartbeat(lease['token'],ttl_seconds=1200)
                    if local_cache:output_budget.heartbeat()
                    else:volume.heartbeat(data_lease['token'],ttl_seconds=1200)
                    guard()
                except BaseException as e:errors.append(str(e));_thread.interrupt_main();return
        thread=threading.Thread(target=watch,daemon=True);thread.start();cache.mkdir()
        catalogue_path=resolve(q['catalogue'],nas);catalogue=load(catalogue_path)
        rows=catalogue_cases(catalogue)
        require((len(rows)==32)==(q['kind']=='timelearner_Data2_closed32_independent_gallery'),
            'data2_gallery_request_catalogue_kind_mismatch')
        package=cache/'package';package.mkdir()
        for name in ['primary.tar.xz','bundle.json']:
            reference=catalogue['objects'][name];resolve(reference,data_root=data)
            write(package/(name+'.archive.json'),reference)
        bundle=load(resolve(catalogue['objects']['bundle.json'],data_root=data))
        require(bundle['expanded_bytes']+q['maximum_gallery_bytes']<=q['maximum_cache_bytes'], 'data2_gallery_restore_allowance')
        restored=cache/'restored'
        if reused is None:
            restoration=restore_native_bundle(package/'bundle.json',restored,compatibility=restoration_mode)
        else:
            require(file_record(Path(reused['proof']['path']))==reused['proof'] and
                file_record(Path(reused['request']['path']))==reused['request'],'data2_gallery_reuse_proof_changed')
            old_request=load(reused['request']['path']);restoration=load(reused['proof']['path']);restored=old/'restored'
            require(old_request['catalogue']==q['catalogue'] and old.name==old_request['job_id'] and
                restoration['archive_sha256']==bundle['archive_sha256'] and
                restoration['archive_members_verified']==len(bundle['members']) and
                restoration['compatibility']==restoration_mode and restoration['source_archive_modified']is False,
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
        write(O/'restoration.json',restoration);guard();cases=[];presentations=set()
        for row in rows:
            phase=row['phase'];require(phase.replace('-','').isalnum() and len(phase)<60,'data2_gallery_phase_scope')
            native=restored/row['native_member_prefix']
            scale_group,topology,normalization=model_presentation(load(native/'job.json')['source_model_data'])
            presentations.add((scale_group,topology,normalization))
            cases.append(dict(id=phase,scale_group=scale_group,title_mode='pattern',
                native_directory=str(restored/row['native_member_prefix']),bundle=file_record(resolve(catalogue['objects']['bundle.json'],data_root=data)),
                primary=catalogue['objects']['primary.tar.xz'],primary_member_prefix=row['native_member_prefix'],
                source_catalog=dict(relative_path=q['catalogue_relative_path'],bytes=q['catalogue']['bytes'],sha256=q['catalogue']['sha256']),
                context_title=topology+' · '+normalization+' · '+phase))
        require(len(presentations)==1,'data2_gallery_mixed_model_presentations')
        write(cache/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases))
        preparation=prepare(cache/'gallery-plan.json',cache/'prepared');timings=[]
        for row in rows:
            phase=row['phase'];audit=load(cache/'prepared/audits'/(phase+'.json'));counts=audit['metrics']['pooled_counts']
            require(audit['frozen_model_verified'] and audit['metrics']['model_revision']==row['model_revision'] and
                audit['metrics']['effective_threshold']==row['threshold'],'data2_gallery_actual_model_or_threshold_differ:'+phase)
            require({k:counts[k]for k in ['TP','FP','FN','TN']}=={k:row['counts'][k]for k in ['TP','FP','FN','TN']},
                'data2_gallery_recomputed_counts_differ:'+phase)
            N=restored/row['native_member_prefix'];spec,observations=load_physical_model_data_evaluation(N/'evaluation.json')
            timings.append(dict(phase=phase,counts=counts,timing=summarize_trial_timing(spec,observations,audit['metrics'])))
        require(preparation['observations']==8*len(rows) and len(timings)==len(rows),'data2_gallery_complete_reanalysis')
        legacy_counts=dict(all32_counts_match=True)if len(rows)==32 else {}
        write(O/'independent-reader.json',dict(execution='completed',all_logical_members_verified=catalogue['logical_members'],
            **legacy_counts,all_declared_counts_match=True,observations=8*len(rows),cases=timings,source_native_ownership_reattested=False,
            restoration_compatibility=restoration['compatibility'],
            original_training_outcome=catalogue['source_training_outcome'],new_Native_calls=0,scientific_verdict=None))
        if 'renderer_source' in q:
            import importlib.util
            renderer_path=C/'renderer.py'
            require(local_cache and renderer_path.resolve(strict=True)==renderer_path and
                not renderer_path.is_symlink() and file_record(renderer_path)==q['renderer_source'],
                'data2_gallery_renderer_source_changed')
            module_spec=importlib.util.spec_from_file_location(
                'Scripts.StructTrain.TimeLearner.publications.declared_gallery_renderer',renderer_path)
            renderer=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(renderer)
            render=renderer.render
            write(O/'renderer-source.json',q['renderer_source'])
        else:
            from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
        soma=render(cache/'prepared/sources.json',cache/'soma-figures',matplotlib_libs=Path(q['plotting_site']),channel_source='soma')
        guard();lt=render(cache/'prepared/sources.json',cache/'LT-figures',matplotlib_libs=Path(q['plotting_site']),
            channel_source='lt_potential',decision_thresholds={scale_group:rows[0]['threshold']})
        guard();require(_source_snapshot(A,q['actor_commit'])==before,'data2_gallery_actor_changed')
        write(O/'terminal.json',dict(execution='completed',independent_primary_readback=True,observations=8*len(rows),
            soma_figures=len(soma['figures']),LT_figures=len(lt['figures']),cache=str(cache),catalogue=q['catalogue'],
            original_training_outcome=catalogue['source_training_outcome'],**legacy_counts,all_declared_counts_match=True,
            restoration_compatibility=restoration['compatibility'],
            visually_reviewed=False,new_Native_calls=0,scientific_verdict=None))
    except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),monitor_errors=errors,new_Native_calls=0));raise
    finally:
        done.set()
        if thread is not None:thread.join(timeout=10)
        if previous is None:os.environ.pop('NMSDK_STRUCTTRAIN_DATA_ROOT',None)
        else:os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']=previous
        if data_lease is not None:volume.release(data_lease['token'],note='Only derived reader/gallery cache retained; source objects unchanged.')
        if output_budget is not None:output_budget.release()
        if lease is not None:pool.release(lease['token'],note='Independent reader and renderer closed; no Native launched.')


if __name__=='__main__':
    sys.dont_write_bytecode=True
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('request',type=Path);run(parser.parse_args().request)
