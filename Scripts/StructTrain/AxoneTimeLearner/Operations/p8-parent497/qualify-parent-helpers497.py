"""Qualify new parent codecs/streaming numeric helpers, never a fake parent.

Fourteen new tests use actual closed495 train0 for decoding and explicit
analytic comparator fixtures for numeric equivalence. Actual Cal remains open.
"""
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
import zlib

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-parent497-source-01'
OUT=D/'Reviews/p8-parent497-helpers-01'
JOB=C/'p8-parent497-job-01'
WINDOW=D/'NativeChecks/p8-scientific495-span25-r01-seq-01/native-gate/native/P8ScientificTrainCal'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_parent497_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=digest)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_parent497_source' and len(own['files'])==12,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_scientific_parent497_helper_qualification',schema_version=1,new_tests=14,
        actual_codec_input='495_train0_already_read_by496',numeric_inputs='explicit_analytic_comparator_fixtures',
        actual_Cal_stream_qualified=False,actual_postcal_export_qualified=False,whole_parent_accepted=False,
        models_allowed=False,compiler_allowed=False,native_replay_allowed=False,full_P8_accepted=False,
        maximum_output_bytes=64*MIB,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    old=D/'Reviews/p8-dense496-window0-01'
    need(natural(read(old/'owner.json')) and read(old/'verification.json')['complete'] is True and
        record(old/'verification.json')==dict(bytes=1126,sha256='74f9a966ff50750427cc7479df0fa94f916a68c7ea25f1b867c25932f4d76f07'),'accepted496_not_repeated')
    return own,p


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_replayed=False,
        whole_parent_accepted=False,full_P8_accepted=False,actual_Cal_stream_qualified=False,actual_postcal_export_qualified=False)
    try:
        own,p=declaration();sys.path.insert(0,str(SDK))
        load('Scripts.StructTrain.TimeLearner.model_identity',OWN/'model_identity.py')
        for name in ('joint_calibration_observation','joint_calibration_series','framed_artifacts','durable_arbor_store_reading',
                     'native_threshold_proposal_reading','test_joint_calibration_observation'):
            load('Scripts.StructTrain.AxoneTimeLearner.'+name,OWN/(name+'.py'))
        load('p8_scientific_artifact_reading',OWN/'p8_scientific_artifact_reading.py')
        load('p8_streaming_calibration_reading',OWN/'p8_streaming_calibration_reading.py')
        path=WINDOW/'train0.json.zlib';prior=read(D/'Reviews/p8-dense496-window0-01/primary-input-records.json')
        protected=record(path);need(prior[str(path)]==protected and 4<protected['bytes']<=128*MIB,'exact_retained_real_window')
        raw=path.read_bytes();declared=int.from_bytes(raw[:4],'big');need(0<declared<=128*MIB,'bounded_actual_JSON_size')
        decoder=zlib.decompressobj();decoded=decoder.decompress(raw[4:],declared+1)
        need(len(decoded)==declared and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'actual_closed_QCompress_input')
        artifact=dict(path=path.name,stored_bytes=len(raw),stored_sha256=protected['sha256'],raw_bytes=len(decoded),
            raw_sha256=hashlib.sha256(decoded).hexdigest(),encoding='qt-qcompress-zlib-v1')
        # This is exact transport metadata, not a fabricated study/Cal output.
        save(OUT/'context.json',dict(actual_window_root=str(WINDOW),actual_train0_record=artifact,
            actual_source_primary_record=dict(path=str(path),**protected),synthetic_parent_created=False))
        (OUT/'fixtures').mkdir();os.environ.update(AXONE_P8_PARENT_READING_CONTEXT=str(OUT/'context.json'),AXONE_P8_PARENT_READING_TEMP=str(OUT/'fixtures'))
        tests=load('test_p8_scientific_parent_reading',OWN/'test_p8_scientific_parent_reading.py');log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'new-tests.log').write_bytes(log.getvalue().encode());state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests']==dict(tests_run=14,failures=0,errors=0,skipped=0),'new_numeric_and_codec_tests')
        need(record(path)==protected,'original_window_changed')
        need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=p['maximum_output_bytes'],'whole_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            retained_primary_unchanged=True,codec_actual_window_read=True,numeric_proposal_equivalent_to_existing_independent_reader=True,
            analytic_fixtures_not_native_observations=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_new_helper_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_parent497_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
