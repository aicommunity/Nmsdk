"""Qualify and materialize P8 source panels only; never execute a neuron model."""
import ast
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'p8-common-input304-source-01';REVIEW=D/'Reviews/p8-common-input304-source-01';OWNER=C/'p8-common-input304-source-owner-01'
BASE='e3fffd3f3f25df3fa9905a8de16fc684dc3e96b0';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def git(repository,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),*args],creationflags=0x08000000)


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_p8_common_input304_source_qualification',finished=False,complete=False,models_executed=False,
        experiments_performed=False,training_repeated=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        package=own['pack'];path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        source=REVIEW/'source';rows=[]
        for workspace in own['files']:
            raw=git(CACHE,'show',own['root_commit']+':'+workspace);path=source/workspace
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);ast.parse(raw)
            rows.append(dict(workspace_path=workspace,**record(path)))
        sys.path.insert(0,str(source/SCRIPTS));import p8_common_input_panels as panels
        corpora={span:git(CACHE/'Bin','show',BASE+':'+panels.corpus_path(span)) for span in panels.SPANS}
        tests=importlib.import_module('test_p8_common_input_panels');tests.CORPORA=corpora;tests.BASE=BASE
        stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (REVIEW/'source-tests.log').write_text(stream.getvalue());state['tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['tests']==dict(tests_run=20,failures=0,errors=0,skipped=0)
        loader=lambda path:corpora[next(span for span in panels.SPANS if path==panels.corpus_path(span))]
        values=panels.configuration_set(loader,corpus_bin_commit=BASE)
        assert values==panels.configuration_set(loader,corpus_bin_commit=BASE) and len(values)==400
        generated=REVIEW/'generated';generated.mkdir();records=[];total=0;fingerprints=set()
        for workspace,raw in sorted(values.items()):
            assert workspace.startswith(panels.PANEL_BASE) and len(raw)<=65536
            total+=len(raw);assert total<=16*1024**2
            value=json.loads(raw);panels.validate(value,corpora[value['span_ms']],corpus_bin_commit=BASE)
            fingerprints.add(value['input_roster_fingerprint_sha256'])
            path=generated/workspace;assert path.resolve().is_relative_to(generated);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            records.append(dict(workspace_path=workspace,id=value['id'],**record(path)))
        assert len(fingerprints)==360
        index=dict(kind='axone_p8_common_input_panel_index',schema_version=1,runtime_execution_allowed=False,
            generator_source_root=own['root_commit'],corpus_bin_commit=BASE,source_files=rows,panels=records,
            panel_count=400,distinct_input_rosters=360,experiments_performed=0,
            full_scientific_matrix_binding_still_required=True,compiler_and_native_acceptance_still_required=True,
            models_executed=False,full_P8_accepted=False)
        index_path=generated/(panels.PANEL_BASE+'index.json');save(index_path,index)
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        state.update(complete=True,producer_root=own['root_commit'],source_records=rows,corpus_bin_commit=BASE,
            corpus_records=[dict(workspace_path=panels.corpus_path(span),**panels.raw_record(raw)) for span,raw in corpora.items()],
            panel_count=400,distinct_input_rosters=360,panel_bytes=total,index=dict(path=str(index_path),**record(index_path)),
            reproducible_exact_bytes=True,original_float_tick_and_decimal_rows_preserved=True,
            per_receiver_calibration_and_test_projection_preserved=True,all_five_sdks_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_p8_common_input304_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/p8-common-input304-source-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:job=owned.wait()
        proof=read(REVIEW/'verification.json');state.update(owned_job=job,verification=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json')))
        assert natural(job) and proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
