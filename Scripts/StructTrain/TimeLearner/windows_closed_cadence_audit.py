"""Reaudit completed Windows cadence observations without calculating models."""
from pathlib import Path
import ctypes
import json
import os
import shutil
import sys
import time
import traceback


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


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--controls',required=True)
    run(parser.parse_args().controls)
