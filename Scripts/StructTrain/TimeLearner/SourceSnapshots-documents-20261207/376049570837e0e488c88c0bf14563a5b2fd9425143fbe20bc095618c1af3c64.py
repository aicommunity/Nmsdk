"""Render archived Windows cadence trials after their independent native audit.

The main256 observations and the eight baseline controls are separate bounded
galleries. Restored primary files are reused; no Train or evaluation is repeated.
"""
import _thread
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import traceback


def load(path):return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf8') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False);stream.write('\n')


def run(controls):
    sys.dont_write_bytecode=True
    controls=Path(controls).resolve(strict=True);q=load(controls/'request.json')
    base=Path('/media/user/Data/TimeLearnerRefactor');out=Path(q['output']);actor=Path(q['actor']);nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
    assert q['kind']=='timelearner_closed_windows_cadence_gallery'and type(q['schema_version'])is int and q['schema_version']==1
    assert controls.parent==base/'requests'and out.parent==base/'readbacks'and not out.exists()
    assert load(nas/'archive.root.json')['authoritative_root']==str(nas)
    out.mkdir();sys.path.insert(0,str(actor));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(nas);os.environ['MPLCONFIGDIR']=str(out/'mpl-config')
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    pool=Reservations.open_existing(base/'resource-reservations.sqlite3');io=Reservations.open_existing(base/'report-reservations.sqlite3')
    lease=thread=None;stop=threading.Event();errors=[]
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))

    def progress(stage,**fields):
        p=out/'progress.pending';write(p,dict(stage=stage,**fields));os.replace(p,out/'progress.json')

    def guard():
        state=pool.inspect();assert not errors and not(out/'cancel.request').exists()
        assert state['available']['memory_bytes']>=q['memory_bytes']and state['available']['disk_bytes']>=q['maximum_output_bytes']
        assert shutil.disk_usage(base).free>=q['minimum_free_bytes']
        cache=nas/q['cache']
        used=_allocated_output_bytes(out)+(_allocated_output_bytes(cache)if cache.exists()else 0)
        assert used<=q['maximum_output_bytes']

    def bound(name,qualified):
        p=controls/name;assert file_record(p)['sha256']==q['helpers'][name]
        s=importlib.util.spec_from_file_location(qualified,p);m=importlib.util.module_from_spec(s);sys.modules[qualified]=m;s.loader.exec_module(m);return m

    try:
        before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before)
        assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_output_bytes'];guard()
        reader=Path(q['reader_output']);terminal=load(reader/'terminal.json')
        assert terminal['validity']=='all264_archive_observations_and35_control_Git_bundles_verified'and terminal['new_Train']is False
        assert file_record(reader/'terminal.json')['sha256']==q['reader_terminal_sha256']
        owner=load(reader/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
        if stat.is_file():
            assert stat.read_text().rsplit(')',1)[1].split()[19]!=owner['start_ticks'], 'closed_gallery_reader_still_present'
        restored=Path(terminal['restored']);assert restored==reader/'restored'and restored.resolve(strict=True)==restored
        lease=io.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(actor,'read'),(controls,'read'),(reader,'read'),(out,'write'),(base/'bounded-primary-io','write')]],ttl_seconds=600)
        write(out/'reservation.json',lease)
        def watched():
            while not stop.wait(10):
                try:guard();io.heartbeat(lease['token'],ttl_seconds=600)
                except BaseException as error:errors.append(str(error));_thread.interrupt_main();return
        thread=threading.Thread(target=watched,daemon=True);thread.start()
        import matplotlib,numpy
        matplotlib.use('Agg');import matplotlib.backends.backend_agg
        libraries={'matplotlib_version':matplotlib.__version__,'numpy_version':numpy.__version__,
                   'matplotlib':file_record(Path(matplotlib.__file__)),'numpy':file_record(Path(numpy.__file__)),
                   'agg':file_record(Path(matplotlib.backends.backend_agg.__file__))}
        write(out/'plot-environment.json',libraries)
        renderer=bound('plot_algorithm_trials.py','Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials')
        gallery=bound('closed_physical_gallery.py','Scripts.StructTrain.TimeLearner.closed_physical_gallery_bound')
        catalog_path=nas/q['source_catalog'];raw=catalog_path.read_bytes()
        assert(len(raw),hashlib.sha256(raw).hexdigest())==(q['source_catalog_bytes'],q['source_catalog_sha256'])
        source=load(catalog_path);assert source['observations']==264 and source['main_conditions']==32 and len(source['cases'])==33
        bundle=reader/'packed/bundle.json';bundle_record=file_record(bundle)
        manifests=[]
        for group,rows,expected in [('main',[r for r in source['cases']if r['phase']!='baseline'],256),('baseline',[r for r in source['cases']if r['phase']=='baseline'],8)]:
            plan=[]
            for row in rows:
                phase=row['phase']
                if phase=='baseline':context='Исходный контроль сохранённой Branch-модели'
                else:
                    cadence,rotation,policy=phase.split('-')
                    context=('Длинный период'if cadence=='long'else'Короткий период')+' · перестановка '+rotation[1:]+' · '+('сброс перед каждой пробой'if policy=='reset'else'сохранение динамики внутри серии')
                plan.append(dict(id='branch-'+phase,scale_group='branch-rs-frozen',title_mode='pattern',context_title=context,
                    native_directory=str(restored/'cases'/phase/'native'),bundle=bundle_record,primary=source['objects']['primary.tar.xz'],
                    primary_member_prefix='cases/'+phase+'/native',source_catalog=dict(relative_path=q['source_catalog'],bytes=len(raw),sha256=q['source_catalog_sha256'])))
            plan_path=out/(group+'-gallery-plan.json');write(plan_path,dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=plan))
            progress('bind-complete-primary-observations',group=group,observations=expected)
            prepared=gallery.prepare(plan_path,out/group);assert prepared['observations']==expected
            progress('render-full-and-positive-views',group=group,observations=expected)
            figures=renderer.render(out/group/'sources.json',out/group/'figures');assert len(figures['figures'])==expected
            assert all(r['soma_count']==1 for r in figures['figures'])
            manifests.append(dict(group=group,observations=expected,figure_manifest=file_record(out/group/'figures/manifest.json')))
        assert not errors and _source_snapshot(actor,q['actor_commit'])==before
        cache=nas/q['cache'];assert cache.parent==nas/'cache/timelearner'and not cache.exists();cache.mkdir()
        inventory={};progress('publish-derived-gallery-cache',observations=264)
        for group in ['main','baseline']:
            for path in(out/group).rglob('*'):
                if not path.is_file():continue
                relative=path.relative_to(out).as_posix();record=file_record(path);target=cache/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
                assert file_record(target)['sha256']==record['sha256'];inventory[relative]=dict(bytes=record['size'],sha256=record['sha256'])
        write(out/'cache-inventory.json',inventory)
        result=dict(kind='timelearner_archived_windows_cadence_gallery',schema_version=1,source_catalog=file_record(catalog_path),
            independent_reader=file_record(reader/'terminal.json'),observations=264,galleries=manifests,all_declared_somas_per_trial=True,
            actual_input_overlay=True,all_observation_samples_retained=True,positive_full_window_and_zoom_views=True,
            cache=q['cache'],indices=[q['cache']+'/'+g+'/figures/index.html'for g in ['main','baseline']],cache_inventory=store(out/'cache-inventory.json',nas),
            plot_environment=libraries,producer_root=q['producer_root'],producer_actor=q['actor_commit'],
            visual_review_complete=False,new_Train=False,threshold_changed=False,source_native_process_ownership_reattested=False,
            full_mode_matrix_accepted=False,scientific_verdict=None)
        write(out/'gallery-report.json',result);reference=store(out/'gallery-report.json',nas)
        target=nas/q['catalog'];assert target.parent==nas/'experiments/2026-11-29'and not target.exists()
        target.write_bytes((out/'gallery-report.json').read_bytes());assert target.read_bytes()==(out/'gallery-report.json').read_bytes()
        write(out/'source-after.json',before)
        write(out/'terminal.json',dict(execution='completed',validity='all264_observations_rendered',catalog=reference,indices=result['indices'],visual_review_complete=False,new_Train=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=errors,new_Train=False));raise
    finally:
        stop.set()
        if thread is not None:thread.join(15)
        if lease is not None:io.release(lease['token'],note='Archive-only cadence gallery closed after stopping its monitor; no native model process was launched.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--controls',required=True);run(p.parse_args().controls)
