"""One resource-contained P1 reader; this program cannot launch a model."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from Scripts.StructTrain.AxoneTimeLearner import conduction_execution as x
from Scripts.StructTrain.AxoneTimeLearner import conduction_matrix as m
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import write,record
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def run(a):
    m.reader_number(a.analysis_only,a.analysis_number);c=x.context(a);h=x.h
    name=c.attempt+f'-analysis-{a.analysis_number:02d}';analysis=c.data/'Experiments'/name
    output=c.data/'Experiments'/('pipeline-'+c.attempt+f'-reader-{a.analysis_number:02d}')
    h.need(not analysis.exists() and not output.exists() and not (c.data/'Seals'/name).exists() and
        not (c.data/'Seals'/output.name).exists(),'conduction_reader_fresh_attempt_required')
    with x.exclusive_dispatch(x.r.control.CONTROL/'conduction-independent-reader.lock'):
        h.need(not (c.data/'Locks/native-worker.lock.group-active.json').exists(),'conduction_reader_unresolved_native_group')
        m.require_closed_readers(c.data,c.attempt);x.claim(c,a.root_commit)
        x.verify_group(c,a.native_group_pointer,a.root_commit,case_id=a.condition_id)
        native=x.verified_native(c,c.data/'Seals'/c.attempt/'pointer.archive.json',a.root_commit)
        minimum=c.config['execution_limits']['minimum_free_bytes']
        h.need(shutil.disk_usage(c.data).free>=minimum+x.META,'conduction_reader_disk_preflight')
        output.mkdir();state=dict(kind=m.PIPELINE,schema_version=1,root_commit=a.root_commit,condition_id=a.condition_id,
            attempt_id=c.attempt,analysis_id=name,analysis_complete=False,finished=False,model_executed=False,
            analysis_only=a.analysis_only,analysis_number=a.analysis_number,reader_started=False,
            all_owned_reader_processes_closed=False,metadata_reservation_automatically_released=False,
            native_pointer=record(native['pointer_path']),native_manifest_sha256=native['pointer']['manifest']['sha256'],
            native_group_pointer=record(a.native_group_pointer),producer_sha256=h.sha(Path(__file__).read_bytes()))
        def save():write(output/'result.json',state,replace=True)
        save();job=None
        try:
            ticket=c.pool.reserve(c.attempt+f'-reader-{a.analysis_number:02d}-metadata',a.condition_id+'_reader',
                a.root_commit,x.META,str(uuid.uuid4()),purpose='analysis')
            state['metadata_ticket']=record(ticket);save()
            arguments=['--source-root',str(c.source),'--data-root',str(c.data),'--root-commit',a.root_commit,
                '--condition-id',a.condition_id,'--native-group-pointer',str(a.native_group_pointer.resolve(strict=True)),
                '--output',str(analysis)]
            paths=[output,analysis,ticket,c.data/'Seals'/name,c.data/'Seals'/output.name]
            stop=None;peak=0;state['reader_started']=True;save()
            try:
                with OwnedWorker(python=sys.executable,entry=c.source/(h.SCRIPTS+'Analyze-Server15ConductionEnvelope.py'),
                    arguments=arguments,output=output/'reader-job',memory_bytes=2*x.GIB,
                    maximum_processes=4,maximum_wall_seconds=1800) as worker:
                    while True:
                        size=x.tree_bytes(paths);peak=max(peak,size)
                        stop=x.guard_reason(size,shutil.disk_usage(c.data).free,minimum)
                        job=worker.cancel() if stop else worker.poll()
                        if job is not None:break
                        time.sleep(.25)
            finally:
                if (output/'reader-job/result.json').exists():job=h.read(output/'reader-job/result.json')
                state['reader_job']=job
            h.need(job is not None and job['all_processes_closed'] is True,'conduction_reader_closure_unknown_reservation_retained')
            state['all_owned_reader_processes_closed']=True
            stop=stop or x.guard_reason(x.tree_bytes(paths),shutil.disk_usage(c.data).free,minimum)
            state.update(metadata_peak_bytes=peak,metadata_stop_reason=stop);save()
            if (analysis/'result.json').is_file():
                with redirect_stdout(io.StringIO()):
                    c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=analysis,role='analysis',
                        seal_id=name,maximum_bytes=x.META,maximum_files=10000))
                    c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,
                        verify_pointer=c.data/'Seals'/name/'pointer.archive.json',maximum_bytes=x.META,maximum_files=10000))
                state['analysis_pointer']=record(c.data/'Seals'/name/'pointer.archive.json');save()
            h.need(stop is None and job['validity']=='valid' and job['execution']=='completed' and job['returncode']==0,
                     'conduction_reader_failed_without_model_replay')
            ptr=h.verified_pointer(c.data,c.data/'Seals'/name/'pointer.archive.json',c.seal,False)
            result=h.read(h.member(c.data,ptr['attempt_relative'])/'result.json')
            m.checked_row(result,c.original,a.root_commit,native['pointer']['manifest']['sha256'],
                h.sha((c.source/(h.SCRIPTS+'Analyze-Server15ConductionEnvelope.py')).read_bytes()))
            h.need(result['group_pointer']==record(a.native_group_pointer),'conduction_reader_group_pointer_changed')
            x.verified_native(c,native['pointer_path'],a.root_commit)
            x.verify_group(c,a.native_group_pointer,a.root_commit,case_id=a.condition_id)
            h.need(x.guard_reason(x.tree_bytes(paths),shutil.disk_usage(c.data).free,minimum) is None,'conduction_reader_final_metadata_guard')
            state['analysis_complete']=True
        except Exception:state['error']=traceback.format_exc()
        state['finished']=True;save()
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',
                seal_id=output.name,maximum_bytes=x.META,maximum_files=10000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,
                verify_pointer=c.data/'Seals'/output.name/'pointer.archive.json',maximum_bytes=x.META,maximum_files=10000))
        return state


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','data-root','native-group-pointer'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    p.add_argument('--analysis-only',action='store_true');p.add_argument('--analysis-number',type=int,default=1)
    v=run(p.parse_args());print(json.dumps({k:v.get(k) for k in ('analysis_complete','condition_id','error')}))
    return 0 if v['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
