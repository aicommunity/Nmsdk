"""Restore and independently audit a complete closed Windows cadence archive.

Only archived DATA and control Git bundles are read. Original Windows ownership
is not reattested, no model is calculated and no legacy run manifest is invented.
The restored native directories can subsequently feed the common figure runner.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import traceback
import _thread


def load(path):return json.loads(Path(path).read_bytes())


def write(path,value):
    with Path(path).open('x',encoding='utf8',newline='\n')as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def sha(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def run(controls):
    sys.dont_write_bytecode=True
    controls=Path(controls).resolve(strict=True);q=load(controls/'request.json');base=Path(q['worker_root'])
    assert q['kind']=='timelearner_closed_windows_cadence_reader'and q['schema_version']==1
    assert base==Path('/media/user/Data/TimeLearnerRefactor')and controls.parent==base/'requests'
    out=Path(q['output']);actor=Path(q['actor']);nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
    assert out.parent==base/'readbacks'and not out.exists()
    assert load(nas/'archive.root.json')['authoritative_root']==str(nas)
    out.mkdir();sys.path.insert(0,str(actor));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(nas)
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    pool=Reservations.open_existing(base/'resource-reservations.sqlite3');io=Reservations.open_existing(base/'report-reservations.sqlite3')
    lease=thread=None;stop=threading.Event();errors=[]

    def progress(stage,**fields):
        pending=out/'progress.pending';write(pending,dict(stage=stage,**fields));os.replace(pending,out/'progress.json')

    def guard():
        state=pool.inspect()
        assert not errors and not(out/'cancel.request').exists()
        assert state['available']['memory_bytes']>=q['memory_bytes']
        assert state['available']['disk_bytes']>=q['maximum_output_bytes']
        memory=dict(line.split(':',1)for line in Path('/proc/meminfo').read_text().splitlines())
        assert int(memory['MemAvailable'].split()[0])*1024>=q['minimum_available_memory_bytes']
        assert shutil.disk_usage(base).free>=q['minimum_free_bytes']
        assert _allocated_output_bytes(out)<=q['maximum_output_bytes']

    def bound(name,qualified):
        path=controls/name;assert file_record(path)['sha256']==q['helpers'][name]
        spec=importlib.util.spec_from_file_location(qualified,path);module=importlib.util.module_from_spec(spec);sys.modules[qualified]=module;spec.loader.exec_module(module);return module

    def git(directory,*args):
        r=subprocess.run(['git','-C',str(directory),'-c','gc.auto=0','-c','maintenance.auto=false',*args],capture_output=True,timeout=120)
        assert r.returncode==0,r.stderr.decode(errors='replace')[-1500:]
        return r.stdout

    try:
        before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before)
        assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_output_bytes'];guard()
        lease=io.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(actor,'read'),(controls,'read'),(out,'write'),(base/'bounded-primary-io','write')]],ttl_seconds=600)
        write(out/'reservation.json',lease)
        def watch():
            while not stop.wait(10):
                try:guard();io.heartbeat(lease['token'],ttl_seconds=600)
                except BaseException as error:errors.append(str(error));_thread.interrupt_main();return
        thread=threading.Thread(target=watch,daemon=True);thread.start()
        portable=bound('portable_primary.py','Scripts.StructTrain.TimeLearner.portable_primary_bound')
        results=bound('frozen_matrix_results.py','Scripts.StructTrain.TimeLearner.frozen_matrix_results_bound')
        catalog_path=nas/q['source_catalog'];raw=catalog_path.read_bytes()
        assert(len(raw),hashlib.sha256(raw).hexdigest())==(q['source_catalog_bytes'],q['source_catalog_sha256'])
        source=load(catalog_path)
        assert source['kind']=='timelearner_closed_windows_frozen_cadence_primary'and source['schema_version']==1
        expected=[f'{c}-r{r}-{p}'for c in ['long','short']for r in range(8)for p in ['reset','preserve']]
        phases=[r['phase']for r in source['cases']]
        assert len(phases)==len(set(phases))==33 and set(phases)==set(expected)|{'baseline'}
        assert source['observations']==264 and source['main_conditions']==32 and source['baseline_conditions']==1
        assert source['restoration_adapter']==portable.RETAIN_ALIASES and source['original_control_git_repositories_bundled']==35
        stage=out/'packed';stage.mkdir();shutil.copyfile(resolve(source['objects']['bundle.json'],nas),stage/'bundle.json')
        write(stage/'primary.tar.xz.archive.json',source['objects']['primary.tar.xz'])
        bundle=load(stage/'bundle.json')
        assert len(bundle['members'])==source['logical_members']and bundle['expanded_bytes']==source['expanded_bytes']<=q['maximum_expanded_bytes']
        progress('restore-all-original-members',members=len(bundle['members']))
        restored=out/'restored';receipt=portable.restore_native_bundle(stage/'bundle.json',restored,compatibility=portable.RETAIN_ALIASES)
        write(out/'restoration.json',receipt);assert receipt['archive_members_verified']==len(bundle['members'])and not receipt['source_archive_modified']
        cases=[]
        for row in source['cases']:
            phase=row['phase'];native=restored/'cases'/phase/'native';progress('full-production-physical-model-audit',phase=phase,completed_cases=len(cases))
            job=load(native/'job.json');model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',native,job,(model,));metrics=audit['metrics']
            assert audit['frozen_model_verified']and metrics['validity']=='valid'and len(metrics['trials'])==8
            assert metrics['model_revision']==source['model_revision']and metrics['effective_threshold']==source['threshold']and metrics['pooled_counts']==row['counts']
            write(out/(phase+'-independent-audit.json'),audit)
            cases.append(dict(phase=phase,execution='completed',validity='valid',counts=metrics['pooled_counts'],observations=8))
        summary=results.summarize([(r['phase'],r)for r in cases],expected,extra_phases=['baseline'])
        assert summary['all_declared_conditions_valid']and summary['extra_control_count']==1
        paired=[]
        for cadence in ['long','short']:
            for rotation in range(8):
                a=restored/'cases'/f'{cadence}-r{rotation}-reset/native';b=restored/'cases'/f'{cadence}-r{rotation}-preserve/native'
                with trial_response_comparison(load(a/'job.json')['source_model_data'],physical_data=True)as compare:check=compare(load(a/'trial-0.json'),load(b/'trial-0.json'))
                assert check['response_preserved'];paired.append(dict(cadence=cadence,rotation=rotation,result=check))
        write(out/'paired-first-trial-controls.json',paired)
        bundles=sorted((restored/'control-git-bundles').glob('*.bundle'));assert len(bundles)==35
        git_proofs=[]
        for packet in bundles:
            name=packet.name.removesuffix('.bundle');archive_control=(restored/name/'frozen-controls')if name in ['controller','independent-audit']else restored/'controls'/name
            target=out/'control-Git-proof'/name;target.mkdir(parents=True)
            git(target,'init','--quiet');git(target,'bundle','verify',str(packet));heads=git(target,'bundle','list-heads',str(packet)).decode().splitlines();commits=sorted({line.split()[0]for line in heads});matching=[]
            for revision in commits:
                git(target,'fetch','--no-recurse-submodules',str(packet),revision)
                files=[];equal=True
                for entry in git(target,'ls-tree','-r','-z',revision).split(b'\0'):
                    if not entry:continue
                    meta,encoded=entry.split(b'\t',1);mode,kind,oid=meta.decode().split();relative=encoded.decode()
                    assert kind=='blob'and mode in ['100644','100755']and not Path(relative).is_absolute()and'..'not in Path(relative).parts
                    path=archive_control/relative;data=git(target,'cat-file','blob',oid)
                    if not path.is_file()or path.is_symlink()or path.read_bytes()!=data:equal=False;break
                    files.append(relative)
                if equal and files:matching.append(dict(commit=revision,tracked_files=len(files)))
            assert matching,'archived_control_bytes_do_not_match_bundle:'+name
            git_proofs.append(dict(name=name,archive_packet_sha256=sha(packet),heads=heads,matching_commits=matching))
        write(out/'all35-control-Git-bundles.json',git_proofs)
        assert catalog_path.read_bytes()==raw and _source_snapshot(actor,q['actor_commit'])==before and not errors
        write(out/'source-after.json',before)
        report=dict(kind='timelearner_closed_windows_cadence_independent_reader',schema_version=1,source_catalog=file_record(catalog_path),primary=source['objects']['primary.tar.xz'],
            model_revision=source['model_revision'],threshold=source['threshold'],restoration=receipt,archive_members_verified=len(bundle['members']),all264_observations_reaudited=True,
            cases=cases,matrix_summary=summary,all35_control_Git_bundles_verified=True,all_control_tracked_bytes_matched=True,paired_first_trial_controls=len(paired),
            restored_directory=str(restored),restored_cache_is_derivative=True,source_archive_unchanged=True,source_native_ownership_reattested=False,
            temporal_figures_complete=False,visual_review_complete=False,full_mode_matrix_accepted=False,new_Train=False,scientific_verdict=None)
        write(out/'report.json',report);reference=store(out/'report.json',nas);target=nas/q['catalog'];assert target.parent==nas/'experiments/2026-11-29'and not target.exists()
        report_raw=(out/'report.json').read_bytes();target.write_bytes(report_raw);assert target.read_bytes()==report_raw
        write(out/'terminal.json',dict(execution='completed',validity='all264_archive_observations_and35_control_Git_bundles_verified',catalog=reference,catalog_relative_path=q['catalog'],restored=str(restored),temporal_figures_pending=True,new_Train=False,scientific_verdict=None))
    except BaseException as error:write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=errors,new_Train=False));raise
    finally:
        stop.set()
        if thread is not None:thread.join(15)
        if lease is not None:io.release(lease['token'],note='Closed Windows archive reader has stopped its monitor; no model process was launched.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--controls',type=Path,required=True);run(parser.parse_args().controls)
