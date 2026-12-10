"""Render a bounded retained phase on Elder or the private M40 plotting environment."""
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def run(controls):
    sys.dont_write_bytecode=True;controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    worker=q.get('worker_host','Elder');assert worker in ('Elder','M40','Worker4');m40=worker=='M40';worker4=worker=='Worker4'
    base=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    host=Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/Nmsdk-experiments' if worker4 else '/home/user/timelearner-refactor')
    assert sys.platform=='linux' and controls.parent==base/'controls'
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    for name,sha in q['files'].items():assert hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha
    sdk=base/'sdk'/('historical-python-support-20261207-a1' if worker!='Elder' else 'elder-console-20261207-a1');sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize,store
    from Scripts.StructTrain.TimeLearner.tree_primary_bundle import restore
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary')
    before=source_closure(sdk)
    if worker!='Elder':
        environment=load(resolve(q['plot_environment'],ctx))
        require(environment['validity']=='valid' and environment['versions']['matplotlib']=='3.10.9' and
            environment['source_unchanged'] and environment.get('worker_host','M40')==worker and environment['source_closure']==before and
            Path(sys.executable)==Path(environment['python']),'gallery_private_plot_environment_not_qualified')
    import shutil
    require(shutil.disk_usage(base).free>=(68 if m40 else 20)*1024**3,'gallery_local_disk_floor')
    require(shutil.disk_usage(ctx.checked()).free>=65*1024**3,'gallery_primary_disk_floor')
    phase=q.get('source_phase','characterisation');extended=q['schema_version']==2
    resources=None
    if extended:
        full='Scripts.StructTrain.TimeLearner.dendr_gallery_phases'
        spec=importlib.util.spec_from_file_location(full,controls/'dendr_gallery_phases.py')
        module=importlib.util.module_from_spec(spec);sys.modules[full]=module;spec.loader.exec_module(module)
        resources=module.profile(phase,worker)
        require(q['kind']=='dendr_timelearner2_retained_phase_figure_request' and q['execution_profile']==resources,
            'gallery_execution_profile_changed')
    else:require(not worker4 and q['schema_version']==1 and q['kind']=='dendr_timelearner2_Cal_figure_request','gallery_request_version')
    ttl=resources['maximum_wall_seconds'] if extended else 3600
    local_reserve=resources['worker_disk_bytes'] if extended else 4*1024**3
    require(shutil.disk_usage(base).free>=(64 if m40 else 16)*1024**3+local_reserve,'gallery_reserved_disk_floor')
    root=ctx.checked();output=base/'readbacks'/q['job_id'];output.mkdir()
    main=Reservations.open_existing(host/'resource-reservations.sqlite3');volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    lease=disk=None
    try:
        access_paths=[dict(path=str(output),access='write'),dict(path=str(sdk),access='read')]
        if worker!='Elder':access_paths.append(dict(path=environment['environment'],access='read'))
        lease=main.reserve('dtl2-'+q['job_id'],access_paths,
            ttl_seconds=ttl,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=local_reserve))
        published=root/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (root/'objects',published)],
            ttl_seconds=ttl,demands=dict(disk_bytes=1024**3))
        for name,full in [('dendr_figure_scales','Scripts.StructTrain.TimeLearner.dendr_figure_scales'),
            ('dendr_figure_sources','Scripts.StructTrain.TimeLearner.dendr_figure_sources'),
            ('renderer','Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials')]:
            spec=importlib.util.spec_from_file_location(full,controls/(name+'.py'));m=importlib.util.module_from_spec(spec);sys.modules[full]=m;spec.loader.exec_module(m)
        end=load(resolve(q['source_terminal'] if extended else q['Cal_terminal'],ctx));package=output/'package';package.mkdir()
        if extended:
            index=load(resolve(end['publication']['references']['bundle/bundle.json'],ctx))
            require(sum(r['bytes'] for r in index['members'].values())<=resources['source_expanded_ceiling_bytes'] and
                index['archive_bytes']<=resources['source_expanded_ceiling_bytes'],'gallery_source_size_not_admitted')
            require(index['members']['controller/result.json']==dict(bytes=q['source_result']['bytes'],sha256=q['source_result']['sha256']) and
                index['members']['controller/cases/'+phase+'/independent-evaluation.json']==dict(
                    bytes=q['phase_result']['bytes'],sha256=q['phase_result']['sha256']),'gallery_phase_source_index_join')
            module.source_is_compatible(load(resolve(q['source_result'],ctx)),phase)
            module.check_phase(load(resolve(q['phase_result'],ctx)),phase)
        for logical,ref in end['publication']['references'].items():
            target=package/logical;target.parent.mkdir(parents=True,exist_ok=True);materialize(ref,target,ctx)
        restore(package/'result.json',output/'restored',restore_links=False)
        index=load(package/'bundle/bundle.json');case=output/'restored/controller/cases'/phase
        prepared=output/'prepared';group=('retained-'+phase if extended else 'first-cal-characterisation')
        result=sys.modules['Scripts.StructTrain.TimeLearner.dendr_figure_sources'].prepare_phase(case,index,
            end['publication']['references']['bundle/primary.tar.xz'],'controller/cases/'+phase,prepared,group,main,lease,
            **(dict(expected_phase=phase) if extended else {}))
        count=resources['observations'] if extended else 17
        require(result['observations']==count,'gallery_requires_exact_phase_count')
        write_json_record(prepared/'source-closure.json',before,output_root=prepared)
        rendered=output/'figures';rendered.mkdir();renderer=sys.modules['Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials']
        for i in range(count):
            for kind in ('soma','lt_potential'):
                renderer.render(prepared/('sources-'+str(i)+'.json'),rendered/(str(i)+'-'+kind),channel_source=kind,
                    decision_thresholds=load(prepared/'decision-thresholds.json') if kind=='lt_potential' else None,
                    shared_scales=load(prepared/(kind+'-scales.json')))
                gc.collect();main.heartbeat(lease['token'],ttl_seconds=ttl);volume.heartbeat(disk['token'],ttl_seconds=ttl)
                require(sum(p.stat().st_size for p in output.rglob('*') if p.is_file())<=local_reserve,'gallery_local_output_ceiling')
        require(source_closure(sdk)==before,'gallery_SDK_changed')
        write_json_record(output/'terminal.json',dict(source_closure=before,source_unchanged=True,execution='completed',validity='valid',observations=count,source_phase=phase,
            renderer_invocations=2*count,native_model_calls=0,visually_reviewed=False,archive_publication_pending=True),output_root=output)
    except BaseException as e:
        write_json_record(output/'failure.json',dict(error=repr(e),native_model_calls=0,automatic_retry=False),output_root=output);raise
    finally:
        if disk:volume.release(disk['token'],note='Retained-phase figure generation closed; source archive unchanged')
        if lease:main.release(lease['token'],note='Retained-phase archived observation readers and figures closed')


if __name__=='__main__':run(sys.argv[1])
