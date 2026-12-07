"""Reaudit completed Windows cadence observations without calculating models."""
from pathlib import Path
import ctypes
import json
import os
import shutil
import sys
import time
import traceback
import hashlib
import importlib.util
import threading
import _thread


def load(p):
    return json.loads(Path(p).read_bytes())


def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:
        json.dump(v,f,indent=2,allow_nan=False);f.write('\n')


def run(controls):
    controls=Path(controls).resolve(strict=True);q=load(controls/'request.json')
    base=Path(q['worker_root']);out=Path(q['output']);source=Path(q['source']);sdk=Path(q['sdk'])
    assert os.name=='nt'and q['kind']=='timelearner_windows_closed_cadence_audit'and q['schema_version']==1
    assert base==Path('D:/Projects/TimeLearnerWorker')and controls.parent==base/'controls'
    assert source.parent==out.parent==base/'jobs'and not out.exists()and source!=out
    assert sdk.is_relative_to(base)and base.resolve(strict=True)==base
    out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
    assert file_record(controls/'frozen_matrix_results.py')['sha256']==q['summary_helper_sha256']
    from frozen_matrix_results import summarize
    api,kernel=_kernel();began=time.monotonic()
    try:
        write(out/'owner.json',dict(pid=os.getpid(),**api.identity(kernel.GetCurrentProcess())))
        assert file_record(Path(__file__))['sha256']==q['worker_sha256']
        parent_owner=load(source/'owner.json');assert not live(api,kernel,parent_owner),'cadence_producer_still_live'
        terminal=load(source/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'
        expected=[f'{c}-r{r}-{p}'for c in ['long','short']for r in range(8)for p in ['reset','preserve']]
        rows=terminal['rows'];summary=summarize([(r['phase'],r)for r in rows],expected,extra_phases=['baseline'])
        assert summary['all_declared_conditions_valid']and summary['extra_control_count']==1
        before=source_closure(sdk);assert before==load(source/'source-before.json')==load(source/'source-after.json')
        write(out/'source-before.json',before)
        # Copy and freeze controls under the actual scheduled user, without
        # changing ownership or safe.directory of the SSH-created seed.
        frozen=out/'frozen-controls';frozen.mkdir()
        for name in ['.gitattributes','request.json','worker.py','dispatch-command.txt','frozen_matrix_results.py']:
            shutil.copyfile(controls/name,frozen/name)
        import subprocess
        for args in [['init','-b','codex/'+out.name],['config','user.name','TimeLearner worker'],['config','user.email','timelearner@localhost'],['config','gc.auto','0'],['config','maintenance.auto','false'],['add','.'],['commit','-qm','Freeze full closed32 cadence reauditor under scheduled user before reading observations']]:
            result=subprocess.run(['git','-C',str(frozen),*args],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
            assert result.returncode==0,result.stderr.decode(errors='replace')
        write(out/'controls-commit.json',dict(commit=subprocess.check_output(['git','-C',str(frozen),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()))
        checked=[]
        for row in rows:
            assert time.monotonic()-began<q['maximum_wall_seconds']and not(out/'cancel.request').exists()
            assert shutil.disk_usage(base).free>=q['minimum_free_bytes']
            memory=api.Memory();memory.length=ctypes.sizeof(memory)
            api.check(api.memory_status(ctypes.byref(memory)))
            assert memory.available_physical>=q['minimum_available_memory_bytes']
            assert sum(p.stat().st_size for p in out.rglob('*')if p.is_file())<=q['maximum_output_bytes']
            case=Path(row['result']);assert case.parent==base/'jobs'
            assert file_record(case/'terminal.json')==row['terminal']
            process=load(case/'process-result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
            owner=load(case/'process/owned-process.json');assert not live(api,kernel,owner),'old_native_process_still_live'
            names=['job.json','execution.json',*[f'trial-{i}.json'for i in range(8)]]
            assert all((case/'native'/name).stat().st_size<=q['maximum_source_file_bytes']for name in names)
            job=load(case/'native/job.json');model=job['source_model_data']
            audited=audit_execution('physical-model-evaluate',case/'native',job,(model,));metrics=audited['metrics']
            assert audited['frozen_model_verified']and metrics['validity']=='valid'and len(metrics['trials'])==8
            assert metrics['model_revision']==terminal['model_revision']and metrics['effective_threshold']==terminal['threshold']
            assert metrics['pooled_counts']==row['counts']
            primary={name:file_record(case/'native'/name)for name in names}
            result=dict(phase=row['phase'],audit=audited,primary=primary,counts=metrics['pooled_counts'],old_native_handle_missing_or_closed=True)
            write(out/(row['phase']+'-independent-audit.json'),result);checked.append(dict(phase=row['phase'],counts=metrics['pooled_counts']))
            pending=out/'progress.pending';write(pending,dict(completed_cases=len(checked),total_cases=len(rows),phase=row['phase']));os.replace(pending,out/'progress.json')
        assert source_closure(sdk)==before and load(source/'terminal.json')==terminal
        write(out/'source-after.json',before)
        write(out/'terminal.json',dict(execution='completed',validity='all264_closed_observations_reaudited',main_conditions=32,baseline_conditions=1,observations=264,main_observations=256,cases=checked,matrix_summary=summary,source_namespaces_unchanged=True,primary_archive_pending=True,full_visual_review_pending=True,new_Train=False,native_model_calculated=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),new_Train=False));raise


def archive(controls):
    """Pack already reaudited closed files once; never repeat model/audit runs."""
    controls=Path(controls).resolve(strict=True);q=load(controls/'request.json')
    base=Path(q['worker_root']);out=Path(q['output']);source=Path(q['source']);audit=Path(q['audit']);sdk=Path(q['sdk'])
    assert os.name=='nt'and q['kind']=='timelearner_windows_closed_cadence_archive'and q['schema_version']==1
    assert base==Path('D:/Projects/TimeLearnerWorker')and controls.parent==base/'controls'
    assert all(p.parent==base/'jobs'for p in [out,source,audit])and len({out,source,audit})==3 and not out.exists()
    out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
    api,kernel=_kernel();stop=threading.Event();thread=None;errors=[];began=time.monotonic()
    try:
        write(out/'owner.json',dict(pid=os.getpid(),**api.identity(kernel.GetCurrentProcess())))
        assert file_record(Path(__file__))['sha256']==q['worker_sha256']
        for directory in [source,audit]:assert not live(api,kernel,load(directory/'owner.json'))
        accepted=load(audit/'terminal.json');original=load(source/'terminal.json')
        assert accepted['validity']=='all264_closed_observations_reaudited'and accepted['observations']==264
        before=source_closure(sdk);assert before==load(audit/'source-after.json')==load(source/'source-after.json')
        nas=Path(q['archive_root']);assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
        assert shutil.disk_usage(nas).free>=q['minimum_archive_free_bytes']+q['maximum_output_bytes']
        helper=controls/'portable_primary.py';assert file_record(helper)['sha256']==q['portable_helper_sha256']
        spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.portable_primary_bound',helper)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        paths={};total=0
        def add(directory,prefix):
            nonlocal total
            assert directory.is_relative_to(base)and directory.resolve(strict=True)==directory
            for folder,dirs,files in os.walk(directory):
                dirs[:]=[d for d in dirs if d!='.git']
                for name in files:
                    if name=='.git':continue
                    p=Path(folder)/name;assert not p.is_symlink()and not p.is_junction()
                    size=p.stat().st_size;total+=size
                    assert size<=q['maximum_source_file_bytes']and total<=q['maximum_source_bytes']and len(paths)<q['maximum_source_files']
                    key=prefix+'/'+p.relative_to(directory).as_posix();assert key not in paths;paths[key]=p
        add(source,'controller');add(audit,'independent-audit')
        git_roots=[('controller',source/'frozen-controls'),('independent-audit',audit/'frozen-controls')]
        for row in original['rows']:
            case=Path(row['result']);assert case.parent==base/'jobs'
            checked=load(audit/(row['phase']+'-independent-audit.json'))
            assert all(file_record(Path(r['path']))==r for r in checked['primary'].values())
            add(case,'cases/'+row['phase']);add(base/'controls'/case.name,'controls/'+row['phase']);add(case.with_name(case.name+'-inputs'),'inputs/'+row['phase'])
            git_roots.append((row['phase'],base/'controls'/case.name))
        import subprocess
        bundles=out/'control-git-bundles';bundles.mkdir()
        for name,directory in git_roots:
            assert(directory/'.git').exists()
            result=subprocess.run(['git','-C',str(directory),'bundle','create',str(bundles/(name+'.bundle')),'--all'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
            assert result.returncode==0,result.stderr.decode(errors='replace')
        add(bundles,'control-git-bundles')
        write(out/'source-inventory-bounds.json',dict(files=len(paths),bytes=total,maximums=q))
        def guard():
            assert not errors and not(out/'cancel.request').exists()
            assert time.monotonic()-began<q['maximum_wall_seconds']
            assert shutil.disk_usage(base).free>=q['minimum_free_bytes']
            assert shutil.disk_usage(nas).free>=q['minimum_archive_free_bytes']
            assert sum(p.stat().st_size for p in out.rglob('*')if p.is_file())<=q['maximum_output_bytes']
        def watch():
            while not stop.wait(3):
                try:guard()
                except BaseException as error:errors.append(str(error));_thread.interrupt_main();return
        guard();thread=threading.Thread(target=watch,daemon=True);thread.start()
        bundle=module.create_native_bundle(paths,out/'packed',dictionary_bytes=32*1024**2,deduplicate_content=True)
        guard();assert source_closure(sdk)==before and load(source/'terminal.json')==original and load(audit/'terminal.json')==accepted
        refs={name:store(out/'packed'/name,nas)for name in ['primary.tar.xz','bundle.json']}
        catalog=dict(kind='timelearner_closed_windows_frozen_cadence_primary',schema_version=1,model_revision=original['model_revision'],threshold=original['threshold'],main_conditions=32,baseline_conditions=1,main_observations=256,observations=264,cases=original['rows'],independent_audit_terminal=file_record(audit/'terminal.json'),objects=refs,logical_members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],source_closure=before,all_original_files_retained=True,original_control_git_repositories_bundled=len(git_roots),all264_native_observations_reaudited_before_packing=True,source_namespaces_unchanged=True,original_symlink_attestation=False,restoration_adapter=module.RETAIN_ALIASES,independent_archive_restore_pending=True,temporal_figures_pending=True,producer_root=q['producer_root'],new_Train=False,scientific_verdict=None)
        write(out/'catalog.json',catalog);ref=store(out/'catalog.json',nas)
        target=nas/q['catalog_relative_path'];assert target.parent==nas/'experiments/2026-11-29'and not target.exists()
        raw=(out/'catalog.json').read_bytes();target.write_bytes(raw);assert target.read_bytes()==raw and hashlib.sha256(raw).hexdigest()==ref['sha256']
        write(out/'terminal.json',dict(execution='completed',validity='all_closed_primary_files_packed_and_stored',catalog=ref,catalog_relative_path=q['catalog_relative_path'],members=len(bundle['members']),archive_bytes=bundle['archive_bytes'],original_files_deleted=False,new_Train=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),new_Train=False));raise
    finally:
        stop.set()
        if thread is not None:thread.join(timeout=10)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--controls',required=True);parser.add_argument('--archive',action='store_true')
    args=parser.parse_args();(archive if args.archive else run)(args.controls)
