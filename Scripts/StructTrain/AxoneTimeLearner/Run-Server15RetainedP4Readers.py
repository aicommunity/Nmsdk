"""Read the eight valid h12 Native cases through the published analysis-only API."""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys

ROOT='11b4de07979ee7cf3f16d844e80a670a31b5f70a'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SOURCE=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def record(path):return dict(bytes=Path(path).stat().st_size,sha256=sha(path))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();sys.dont_write_bytecode=True
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','h12_reader_server15')
    plan_path=a.plan.resolve(strict=True);before=record(plan_path);plan=read(plan_path)
    need(plan['kind']=='axone_retained_h12_readers_plan' and plan['schema_version']==1 and plan['root_commit']==ROOT and
        plan['models_requested']is False and plan['analysis_only']is True and plan['analysis_number']==2 and
        len(plan['cases'])==8 and len(plan['excluded_failed_native'])==2,'h12_reader_finite_scope')
    output=a.output.resolve();need(not output.exists() and output.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')),
        'h12_reader_fresh_controller_output');output.mkdir()
    os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    sys.path[:0]=[str(SOURCE),str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner')]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    closure=source_closure(SOURCE);need(closure['root']['head']==ROOT,'h12_reader_frozen_source')
    path=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
    spec=importlib.util.spec_from_file_location('retained_h12_sealer',path);seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    data,_,_=seal.root_identity(DATA,ARCHIVE)
    group_path=data/'Experiments/main-native-11b4de07-h12-01/result.json'
    need(record(group_path)==plan['source_group_result'],'h12_reader_original_group_changed')
    group=read(group_path);need(group['finished']is True and group['all_owned_worker_jobs_closed']is True,
        'h12_reader_group_not_closed')
    actual={}
    for sid,row in group['cases'].items():actual[sid]=read(data/'NativeChecks'/row['attempt_id']/'result.json')['native_checks_passed']
    need({r['condition_id']for r in plan['cases']}=={sid for sid,passed in actual.items()if passed} and
        set(plan['excluded_failed_native'])=={sid for sid,passed in actual.items()if not passed},'h12_reader_quality_selection_changed')
    entry=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/run_main_matrix_case.py'
    need(record(entry)==plan['reader_pipeline_record'],'h12_reader_published_pipeline_changed')
    state=dict(kind='axone_retained_h12_reader_sequence',schema_version=1,finished=False,complete=False,
        root_commit=ROOT,plan=before,models_executed=False,new_training_performed=False,cases=[])
    def save():(output/'state.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    for row in plan['cases']:
        sid=row['condition_id'];native=data/'Seals'/row['attempt_id']/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=native,maximum_bytes=16*1024**3,maximum_files=20000))
        need(record(native)==row['native_pointer_record'] and read(native)['status']['native_checks_passed']is True,
            'h12_reader_requires_valid_individual_native')
        args=['--source-root',str(SOURCE),'--runtime',row['runtime'],'--cache',plan['cache'],'--data-root',str(data),
            '--root-commit',ROOT,'--condition-id',sid,'--canonical-phase-pointer',plan['canonical_phase_pointer'],
            '--analysis-only','--analysis-number','2']
        name=row['attempt_id']+'-analysis-02';pointer=data/'Seals'/name/'pointer.archive.json'
        if not pointer.exists():
            job_dir=output/(row['attempt_id']+'-job')
            with OwnedWorker(python=sys.executable,entry=entry,arguments=args,output=job_dir,memory_bytes=10*1024**3,
                maximum_processes=16,maximum_wall_seconds=15000)as worker:job=worker.wait()
            need(job['all_processes_closed']is True and job['execution']=='completed' and job['returncode']==0,
                'h12_reader_failed_no_native_retry')
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=pointer,maximum_bytes=64*1024**3,maximum_files=1000000))
        result=read(data/'Experiments'/name/'result.json')
        need(result['analysis_complete']is True and result['native_execution_verified']is True,'h12_reader_independent_audit_failed')
        state['cases'].append(dict(condition_id=sid,native_pointer=str(native),analysis_pointer=str(pointer),
            training_complete=result['training']['exact'],training_state=result['training']['state'],
            presentations=result['training']['presentations']));save()
        need(record(plan_path)==before and source_closure(SOURCE)==closure,'h12_reader_inputs_changed')
    state.update(finished=True,complete=True);save();print(json.dumps(state));return 0


if __name__=='__main__':raise SystemExit(main())
