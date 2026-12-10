"""Render all 17 first-Cal observations from retained bytes on Elder or private M40 plotting environment."""
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def run(controls):
    sys.dont_write_bytecode=True;controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    m40=q.get('worker_host','Elder')=='M40';assert q.get('worker_host','Elder') in ('Elder','M40')
    base=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    host=Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/timelearner-refactor')
    assert sys.platform=='linux' and controls.parent==base/'controls'
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    for name,sha in q['files'].items():assert hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha
    sdk=base/'sdk'/('historical-python-support-20261207-a1' if m40 else 'elder-console-20261207-a1');sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize,store
    from Scripts.StructTrain.TimeLearner.tree_primary_bundle import restore
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary')
    before=source_closure(sdk)
    if m40:
        environment=load(resolve(q['plot_environment'],ctx))
        require(environment['validity']=='valid' and environment['versions']['matplotlib']=='3.10.9' and
            environment['source_unchanged'] and environment['source_closure']==before and
            Path(sys.executable)==Path(environment['python']),'gallery_private_plot_environment_not_qualified')
    import shutil
    require(shutil.disk_usage(base).free>=(68 if m40 else 20)*1024**3,'gallery_local_disk_floor')
    require(shutil.disk_usage(ctx.checked()).free>=65*1024**3,'gallery_primary_disk_floor')
    root=ctx.checked();output=base/'readbacks'/q['job_id'];output.mkdir()
    main=Reservations.open_existing(host/'resource-reservations.sqlite3');volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    lease=disk=None
    try:
        resources=[dict(path=str(output),access='write'),dict(path=str(sdk),access='read')]
        if m40:resources.append(dict(path=environment['environment'],access='read'))
        lease=main.reserve('dtl2-'+q['job_id'],resources,
            ttl_seconds=3600,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=4*1024**3))
        published=root/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in (root/'objects',published)],
            ttl_seconds=3600,demands=dict(disk_bytes=1024**3))
        for name,full in [('dendr_figure_scales','Scripts.StructTrain.TimeLearner.dendr_figure_scales'),
            ('dendr_figure_sources','Scripts.StructTrain.TimeLearner.dendr_figure_sources'),
            ('renderer','Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials')]:
            spec=importlib.util.spec_from_file_location(full,controls/(name+'.py'));m=importlib.util.module_from_spec(spec);sys.modules[full]=m;spec.loader.exec_module(m)
        end=load(resolve(q['Cal_terminal'],ctx));package=output/'package';package.mkdir()
        for logical,ref in end['publication']['references'].items():
            target=package/logical;target.parent.mkdir(parents=True,exist_ok=True);materialize(ref,target,ctx)
        restore(package/'result.json',output/'restored',restore_links=False)
        index=load(package/'bundle/bundle.json');case=output/'restored/controller/cases/characterisation'
        prepared=output/'prepared';group='first-cal-characterisation'
        result=sys.modules['Scripts.StructTrain.TimeLearner.dendr_figure_sources'].prepare_phase(case,index,
            end['publication']['references']['bundle/primary.tar.xz'],'controller/cases/characterisation',prepared,group,main,lease)
        require(result['observations']==17,'first_gallery_requires_exact_seventeen')
        write_json_record(prepared/'source-closure.json',before,output_root=prepared)
        rendered=output/'figures';rendered.mkdir();renderer=sys.modules['Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials']
        for i in range(17):
            for kind in ('soma','lt_potential'):
                renderer.render(prepared/('sources-'+str(i)+'.json'),rendered/(str(i)+'-'+kind),channel_source=kind,
                    decision_thresholds=load(prepared/'decision-thresholds.json') if kind=='lt_potential' else None,
                    shared_scales=load(prepared/(kind+'-scales.json')))
                gc.collect();main.heartbeat(lease['token'],ttl_seconds=3600);volume.heartbeat(disk['token'],ttl_seconds=3600)
        require(source_closure(sdk)==before,'gallery_SDK_changed')
        write_json_record(output/'terminal.json',dict(source_closure=before,source_unchanged=True,execution='completed',validity='valid',observations=17,
            renderer_invocations=34,native_model_calls=0,visually_reviewed=False,archive_publication_pending=True),output_root=output)
    except BaseException as e:
        write_json_record(output/'failure.json',dict(error=repr(e),native_model_calls=0,automatic_retry=False),output_root=output);raise
    finally:
        if disk:volume.release(disk['token'],note='First-Cal figure generation closed; source archive unchanged')
        if lease:main.release(lease['token'],note='First-Cal archived observation readers and figures closed')


if __name__=='__main__':run(sys.argv[1])
