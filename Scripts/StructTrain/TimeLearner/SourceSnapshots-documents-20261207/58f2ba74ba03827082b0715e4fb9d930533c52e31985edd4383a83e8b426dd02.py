"""Independently restore, audit and illustrate every closed cadence trial."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import threading
import traceback
import _thread


def load(p):return json.loads(Path(p).read_bytes())


def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:
        json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


def run(controls):
    c=Path(controls).resolve(strict=True);q=load(c/'request.json');base=Path('/home/user/Nmsdk-experiments');out=Path(q['output']);actor=Path(q['actor'])
    assert q['kind']=='timelearner_linux_closed_cadence_report'and q['schema_version']==1
    assert c.parent==base/'requests'and out.parent==base/'readbacks'and not out.exists()
    nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
    out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(actor));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(nas);os.environ['MPLCONFIGDIR']=str(out/'mpl-config')
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,ALIAS_ADAPTER
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
    from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
    from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
    def libraries():
        return {p.relative_to(Path(q['plot_libs'])).as_posix():file_record(p)for p in Path(q['plot_libs']).rglob('*')if p.is_file()}
    registry=Reservations.open_existing(base/'resource-reservations.sqlite3');lease=thread=None;stop=threading.Event();errors=[]
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    def progress(stage,**fields):
        p=out/'progress.pending';write(p,dict(stage=stage,**fields));os.replace(p,out/'progress.json')
    try:
        before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before)
        assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
        assert file_record(Path(q['plot_runtime']['path']))==q['plot_runtime']
        runtime=load(q['plot_runtime']['path']);assert 'matplotlib==3.9.4'in runtime['resolved_requirements']
        lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(actor,'read'),(c,'read'),(Path(q['plot_libs']),'read'),(out,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_output_bytes']));write(out/'reservation.json',lease)
        def monitor():
            while not stop.wait(10):
                try:
                    registry.heartbeat(lease['token'],ttl_seconds=600)
                    assert shutil.disk_usage(base).free>=q['minimum_free_bytes']
                    assert _allocated_output_bytes(out)<=q['maximum_output_bytes']
                    assert shutil.disk_usage(nas).free>=q['minimum_archive_free_bytes']
                    assert not(out/'cancel.request').exists()
                except BaseException as e:errors.append(str(e));_thread.interrupt_main();return
        thread=threading.Thread(target=monitor,daemon=True);thread.start()
        libs_before=libraries();write(out/'plot-libraries-before.json',libs_before)
        catalog_path=nas/q['source_catalog_relative_path'];assert catalog_path.parent==nas/'experiments/2026-11-29'and file_record(catalog_path)['sha256']==q['source_catalog_sha256']
        source=load(catalog_path);assert source['complete_conditions']==8 and source['complete_observations']==64
        bundle_source=resolve(source['objects']['bundle.json'],nas);primary=resolve(source['objects']['primary.tar.xz'],nas)
        stage=out/'packed';stage.mkdir();shutil.copyfile(bundle_source,stage/'bundle.json');write(stage/'primary.tar.xz.archive.json',source['objects']['primary.tar.xz'])
        bundle=load(stage/'bundle.json');assert len(bundle['members'])==source['logical_members']and bundle['archive_sha256']==source['objects']['primary.tar.xz']['sha256']
        progress('restore-primary',members=len(bundle['members']))
        restored=out/'restored';receipt=restore_native_bundle(stage/'bundle.json',restored,compatibility=ALIAS_ADAPTER);write(out/'restoration.json',receipt)
        assert receipt['archive_members_verified']==len(bundle['members'])and receipt['source_archive_modified']is False
        phases=[r['phase']for r in source['cases']];assert len(phases)==len(set(phases))==8 and set(phases)==set(q['expected_phases'])
        cases=[]
        for i,row in enumerate(source['cases']):
            phase=row['phase'];root=restored/'matrix'/phase;progress('audit-complete-native-case',phase=phase,completed_cases=i)
            audit=audit_run_manifest(root/'run/run-manifest.json');assert audit['run_evidence_consistent']
            original=load(root/'run/run-manifest.json');metrics=original['analysis']['metrics']
            assert metrics['validity']=='valid'and metrics['model_revision']==source['model_revision']and metrics['effective_threshold']==source['threshold']
            assert metrics['pooled_counts']==row['counts']and len(metrics['trials'])==8
            assert load(root/'condition.json')['condition_fingerprint']==row['condition_fingerprint']
            write(out/(phase+'-independent-audit.json'),dict(audit=audit,counts=metrics['pooled_counts'],model_revision=metrics['model_revision'],condition_fingerprint=row['condition_fingerprint']))
            cases.append(dict(phase=phase,counts=metrics['pooled_counts'],condition_fingerprint=row['condition_fingerprint']))
        paired=[]
        rotations=sorted({int(p.split('-')[1][1:])for p in phases})
        for cadence in ['long','short']:
            for rotation in rotations:
                a=restored/'matrix'/f'{cadence}-r{rotation}-reset/run/native';b=restored/'matrix'/f'{cadence}-r{rotation}-preserve/run/native'
                model=load(a/'job.json')['source_model_data']
                with trial_response_comparison(model,physical_data=True)as compare:r=compare(load(a/'trial-0.json'),load(b/'trial-0.json'))
                assert r['response_preserved'];paired.append(dict(cadence=cadence,rotation=rotation,result=r))
        write(out/'paired-first-trial-controls.json',paired)
        module=q['gallery_module'];p=Path(module['path']);assert file_record(p)==module
        spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_physical_gallery_bound',p);gallery=importlib.util.module_from_spec(spec);spec.loader.exec_module(gallery)
        plan=[]
        for row in cases:
            phase=row['phase'];cadence,rotation,policy=phase.split('-')
            context=('Длинный период'if cadence=='long'else'Короткий период')+' · перестановка '+rotation[1:]+' · '+('сброс перед каждой пробой'if policy=='reset'else'сохранение динамики внутри серии')
            plan.append(dict(id='classic-'+phase,scale_group='classic-rs-frozen',title_mode='pattern',context_title=context,
                native_directory=str(restored/'matrix'/phase/'run/native'),bundle=file_record(stage/'bundle.json'),primary=source['objects']['primary.tar.xz'],primary_member_prefix='matrix/'+phase+'/run/native',
                source_catalog=dict(relative_path=q['source_catalog_relative_path'],bytes=catalog_path.stat().st_size,sha256=q['source_catalog_sha256'])))
        write(out/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=plan));progress('prepare-gallery-primary',observations=64)
        preparation=gallery.prepare(out/'gallery-plan.json',out/'gallery');write(out/'gallery-preparation-readback.json',preparation);assert preparation['observations']==64
        progress('render-all-observations',observations=64)
        figures=render(out/'gallery/sources.json',out/'gallery/figures',matplotlib_libs=q['plot_libs']);assert len(figures['figures'])==64
        assert all(row['soma_count']==q['expected_soma_count']for row in figures['figures'])
        assert libraries()==libs_before and _source_snapshot(actor,q['actor_commit'])==before and not errors
        write(out/'source-after.json',before)
        progress('publish-derived-gallery-cache',figures=64)
        cache=nas/q['cache_relative_path'];assert cache.parent==nas/'cache/timelearner'and not cache.exists();cache.mkdir()
        cache_files={}
        for path in (out/'gallery').rglob('*'):
            if not path.is_file():continue
            relative=path.relative_to(out/'gallery').as_posix();record=file_record(path);dest=cache/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dest)
            digest=hashlib.sha256()
            with dest.open('rb')as f:
                for block in iter(lambda:f.read(1024**2),b''):digest.update(block)
            assert digest.hexdigest()==record['sha256'];cache_files[relative]=dict(bytes=record['size'],sha256=record['sha256'])
        write(out/'cache-inventory.json',cache_files)
        result=dict(kind='timelearner_closed_cadence_independent_report',schema_version=1,source_catalog=file_record(catalog_path),primary=source['objects']['primary.tar.xz'],restoration=receipt,cases=cases,
            observations=64,paired_initial_resets_preserved=True,all_native_manifests_reaudited=True,frozen_models_and_thresholds_preserved=True,
            figures=64,somas_per_trial=q['expected_soma_count'],all_declared_somas_per_trial=True,actual_input_overlay=True,all_observation_samples_retained=True,positive_full_window_and_zoom_views=True,
            cache_relative_path=q['cache_relative_path'],cache_index=q['cache_relative_path']+'/figures/index.html',cache_inventory=store(out/'cache-inventory.json',nas),
            matplotlib_runtime=q['plot_runtime'],plot_libraries_unchanged=True,producer_root=q['producer_root'],producer_actor=q['actor_commit'],
            independent_primary_readback_complete=True,visual_review_complete=False,source_native_process_ownership_reattested=False,new_Train=False,threshold_changed=False,full_mode_matrix_accepted=False,scientific_verdict=None)
        write(out/'independent-report.json',result);reference=store(out/'independent-report.json',nas);target=nas/q['catalog_relative_path'];assert target.parent==nas/'experiments/2026-11-29'and not target.exists()
        raw=(out/'independent-report.json').read_bytes();target.write_bytes(raw);assert target.read_bytes()==raw
        write(out/'terminal.json',dict(execution='completed',validity='all64_observations_reaudited_and_rendered',catalog=reference,cache_index=result['cache_index'],visual_review_complete=False,new_Train=False,scientific_verdict=None))
    except BaseException as e:
        write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None));raise
    finally:
        stop.set()
        if thread is not None:thread.join(timeout=10)
        if lease is not None:registry.release(lease['token'],note='Independent data/figure job closed; no native model executed')


def main():
    p=argparse.ArgumentParser();p.add_argument('--controls',required=True);run(p.parse_args().controls)


if __name__=='__main__':main()
