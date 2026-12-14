"""Qualify the numeric reader with faults and two real retained negative windows."""
import ast
import hashlib
import importlib.util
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
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'first-reference334-source-01';OWNER=C/'first-reference334-owner-01';OUT=D/'Reviews/first-reference334-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path.insert(0,str(BASE))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw)


def git(*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),*args],creationflags=0x08000000)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_first_reference334_reader_qualification',finished=False,complete=False,models_executed=False,
        native7_executed=False,old_native13_promoted=False,scientific_gain_series_read=False,full_P8_accepted=False)
    inputs={}
    def document(path):
        inputs[str(path)]=record(path)
        return read(path)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            pack=C/item['name'];assert record(pack)=={k:item[k] for k in ('bytes','sha256')}
            with pack.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git('show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git('rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',own['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-feedback-first-reference-reader-v1.json'],creationflags=0x08000000)
        policy=json.loads(raw);assert policy['synthetic_fault_tests']==19 and policy['expected_conditions']==7 and not policy['runtime_execution_allowed']
        tools=OUT/'tools';tools.mkdir()
        for name in ('feedback_first_reference_reading.py','test_feedback_first_reference_reading.py'):
            raw=git('show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+name);ast.parse(raw);(tools/name).write_bytes(raw)
        sys.path.insert(0,str(tools));reader=load('feedback_first_reference_reading',tools/'feedback_first_reference_reading.py')
        assert policy['expected_gains']==list(reader.GAINS) and policy['expected_samples_per_condition']==601 and policy['potential_units']=='arbitrary_model_units'
        tests=load('test_feedback_first_reference_reading',tools/'test_feedback_first_reference_reading.py')
        stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue());state['tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['tests']==dict(tests_run=19,failures=0,errors=0,skipped=0)
        prior_path=D/'Reviews/bank13-diagnostics325-02/verification.json';prior=document(prior_path)
        assert inputs[str(prior_path)]==dict(bytes=67459,sha256='6b3449566c242f94b1ff340ff54f99a97bcbda963a1b95fd96b70a05869d9cca')
        native=D/'NativeChecks/bank-targeted13-4429c5d8-01'
        process=document(native/'native-gate/process/result.json');terminal=document(native/'result.json')
        assert process['all_processes_closed'] and process['validity']=='valid' and process['returncode']==1 and not process['descendants_terminated']
        assert process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed'
        assert terminal['complete'] and not terminal['native_checks_passed'] and terminal['gate']['inventory']['observed']==13
        assert terminal['source_commit']=='4429c5d86a709e7a4d0b319f7756944dc9347958'
        assert len(terminal['gate']['inventory']['failed_test_ids'])==6
        readings=[]
        for mode in ('Ns','Rs'):
            folder=native/'native-gate/native/AxoneManagedTraining'/('Actual'+mode+'NormalizationWritesHaveADistinctDomain')
            probe=document(folder/'probe0.json');csv_path=folder/'probe0.csv';inputs[str(csv_path)]=record(csv_path)
            assert 0<csv_path.stat().st_size<=reader.MAX_BYTES
            value=reader.read_probe(probe,csv_path.read_bytes(),gain=2.)
            old=next(c for c in prior['cases'] if c['family']=='managed' and c['mode']==mode)
            assert not value['native_observation_valid'] and value['native_reasons']==old['native_observation_reasons']
            assert value['native_peaks']==old['native_peak_diagnostics'] and value['native_burst_assignments']==old['native_burst_assignments']
            for new,previous in zip(value['potentials'],old['trace']['potentials']):
                for key in ('name','minimum','maximum','final','numerical_local_maximum_count','largest_local_maxima'):assert new[key]==previous[key]
            assert value['samples']==601 and value['events']['source'][0]['onset_tick']==20 and value['events']['source'][1]['onset_tick']==180
            readings.append(dict(mode=mode,reading=value))
        assert len({v['reading']['source_and_terminal_signature'] for v in readings})==1
        assert len({v['reading']['receiver']['fixed_receiver_signature'] for v in readings})==1
        for path,value in inputs.items():
            if path!=str(prior_path):assert prior['inputs'][path]==value
        assert all(record(path)==value for path,value in inputs.items())
        state.update(complete=True,producer_root=own['root_commit'],retained_negative_windows=2,retained_samples_read=1202,
            original_input_files_unchanged=True,readings=readings,inputs=inputs,
            two_baselines_are_not_the_new_seven_condition_gain_series=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_first_reference334_reader_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/first-reference334-source-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
