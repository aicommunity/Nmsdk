"""Qualify the new dense reader on real closed495 train0; never replay Native.

The parent may keep calculating later windows. Only immutable train0 JSON/QCF
and actual input/identity records are read. Whole TrainCal stays unaccepted.
"""
import ast
import copy
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback
import zlib

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-dense496-source-01'
OUT=D/'Reviews/p8-dense496-window0-01'
JOB=C/'p8-dense496-job-01'
PRIMARY=D/'NativeChecks/p8-scientific495-span25-r01-seq-01'
WINDOW=PRIMARY/'native-gate/native/P8ScientificTrainCal'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_dense496_'+reason)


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
    need(own['kind']=='axone_P8_dense496_source' and len(own['files'])==9,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_scientific_dense496_window_qualification',schema_version=1,actual_parent_attempt='p8-scientific495-span25-r01-seq-01',
        closed_window='train0',receivers=1,frequency_hz=20000,samples=30001,expected_scalars=450015,actual_output_fault_controls=6,
        models_allowed=False,compiler_allowed=False,native_replay_allowed=False,whole_parent_accepted=False,full_P8_accepted=False,
        native_frame_comparison_qualified=False,maximum_output_bytes=64*MIB,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)), 'published_scope')
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    identity=read(PRIMARY/'native-gate/process/owned-process.json')
    need(identity['pid']==4892 and identity['creation_filetime']=='134413740863653511' and
        identity['job_name']=='Local\\TimeLearner-032222ab-043a-44f9-97fa-0cc4be785c55' and
        identity['runtime_fingerprint']=='7378aa812719cf1d0f5346555c9ed8b24eb86dd5fa53d591e283b66aabd5c18c','exact_original_native_identity')
    handle=opening(0x1000|0x100000,False,identity['pid']);observation=dict(expected_identity=identity,whole_parent_accepted=False)
    if handle:
        try:
            actual=windows.identity(handle);need(actual['creation_filetime']==identity['creation_filetime'],'native_pid_reused')
            status=windows.wait(handle,0);need(status in (0,258),'native_handle_wait')
            observation.update(actual_identity=actual,handle_signaled=status==0)
        finally:windows.close(handle)
    else:
        closed=read(PRIMARY/'native-gate/process/result.json')
        need(closed['all_processes_closed'] is True and closed['process_times']['creation_filetime']==identity['creation_filetime'],'native_missing_without_actual_terminal')
        observation.update(actual_closed_process=closed)
    save(OUT/'parent-process-observation.json',observation)
    return own,p


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_replayed=False,
        whole_parent_accepted=False,full_P8_accepted=False,native_frame_comparison_qualified=False)
    try:
        own,p=declaration()
        # These exact published helpers live only in this reader process.
        # No frozen SDK file or live model is patched.
        load('Scripts.StructTrain.TimeLearner.model_identity',OWN/'model_identity.py')
        load('Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation',OWN/'joint_calibration_observation.py')
        load('Scripts.StructTrain.AxoneTimeLearner.framed_artifacts',OWN/'framed_artifacts.py')
        artifacts=load('Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading',OWN/'durable_arbor_store_reading.py')
        evidence=load('Scripts.StructTrain.TimeLearner.native_evidence',OWN/'native_evidence.py')
        diagnostics=load('Scripts.StructTrain.TimeLearner.probe_diagnostics',OWN/'probe_diagnostics.py')
        dense=load('p8_scientific_dense_reading',OWN/'p8_scientific_dense_reading.py')
        condition=read(PRIMARY/'runtime-case.json');need(record(PRIMARY/'runtime-case.json')==dict(bytes=36034,
            sha256='7f59257d3c537c1b59ef84d9e7c46fb16e2421786fc020ddb8daf628078440a9') and
            condition['id']=='p8s_span25_r01_same_o7_uniform_managed_seq' and condition['independent_Test_available_to_training'] is False,'actual_native_case')
        bindings=condition['training_binding'];targets=bindings['receiver_targets'];ids=[r['receiver_id'] for r in targets]
        need(ids==['R01'] and bindings['receiver_count']==1,'first_actual_receiver')
        protected={str(PRIMARY/'runtime-case.json'):record(PRIMARY/'runtime-case.json')}
        path=WINDOW/'train0.json.zlib';need(4<path.stat().st_size<=128*MIB,'closed_window_json_size')
        raw=path.read_bytes();declared=int.from_bytes(raw[:4],'big');need(0<declared<=128*MIB,'bounded_declared_json')
        decoder=zlib.decompressobj();decoded=decoder.decompress(raw[4:],declared+1)
        need(len(decoded)==declared and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'closed_window_qcompress')
        value=artifacts.strict_json(decoded);protected[str(path)]=record(path)
        need(value['capture_complete'] is True and value['receiver_id']=='R01' and value['traces']['samples']==30001,'closed_native_train0')
        reference=value['traces'];qcf=WINDOW/reference['dense']['path'];protected[str(qcf)]=record(qcf)
        need(record(qcf)=={k:reference['dense']['stored_'+k] for k in ('bytes','sha256')},'actual_primary_QCF_record')
        source_ticks=targets[0]['original_row']['expected_source_ticks']
        result=dense.read_window(WINDOW,reference,ids,source_ticks,projection=OUT/'actor-projection.csv',actor_id='R01')
        need(result['samples']==30001 and result['scalars']==450015 and result['every_dense_scalar_read'] is True,'full_dense_window_read')
        dense.same_events(result['source_events'],value['source_events'])
        for actual,saved in zip(result['receivers'][0]['terminal_events'],value['terminal_events']):dense.same_events(actual,saved)
        need(len(value['terminal_events'])==4,'all_saved_terminal_paths')
        tree=artifacts.identity(value['tree_model_identity']);receiver=artifacts.identity(value['receiver_model_identity'],4)
        packet=value['evidence'];probe=evidence.audit_axone_probe(packet,OUT/'actor-projection.csv')
        wave_diagnostics=None
        if not probe['valid_observation']:
            observation,spec,frequency,samples,channels,quality=diagnostics.read_partial_probe(packet,OUT/'actor-projection.csv')
            need(quality['recorded_window_complete'] is True and channels==4 and frequency==20000 and len(samples)==30001,'complete_negative_probe_projection')
            wave_diagnostics=diagnostics.audit_recorded_wave_diagnostics(observation,spec,samples,quality)
        save(OUT/'actual-window-reading.json',dict(dense=result,probe=probe,wave_diagnostics=wave_diagnostics,
            tree_sha256=tree,receiver_sha256=receiver,packet_preserved=value['packet_preserved'],training_outcome_not_inferred=True))
        controls=[]
        def rejected(name,operation):
            try:operation()
            except (ValueError,KeyError,TypeError,IndexError):controls.append(name)
            else:raise ValueError('P8_dense496_fault_accepted_'+name)
        rejected('wrong_receiver_header',lambda:dense.read_window(WINDOW,reference,['R02'],source_ticks))
        ticks=list(source_ticks);ticks[0]+=1
        rejected('wrong_actual_source_ticks',lambda:dense.read_window(WINDOW,reference,ids,ticks))
        for key in ('stored_sha256','raw_sha256'):
            wrong=copy.deepcopy(reference);wrong['dense'][key]='0'*64
            rejected('wrong_'+key,lambda wrong=wrong:dense.read_window(WINDOW,wrong,ids,source_ticks))
        fixture=OUT/'truncated';fixture.mkdir();destination=fixture/qcf.name;shutil.copyfile(qcf,destination)
        with destination.open('r+b') as stream:stream.truncate(destination.stat().st_size-1)
        rejected('truncated_primary_frame',lambda:dense.read_window(fixture,reference,ids,source_ticks))
        wrong_events=copy.deepcopy(value['source_events']);wrong_events[0]['peak']+=.01
        rejected('changed_stored_source_event_peak',lambda:dense.same_events(result['source_events'],wrong_events))
        need(len(controls)==6,'all_six_actual_output_fault_controls')
        need(all(record(path)==ref for path,ref in protected.items()),'closed_primary_inputs_changed')
        need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=p['maximum_output_bytes'],'whole_reader_output_budget')
        save(OUT/'primary-input-records.json',protected)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_window='train0',
            samples=30001,dense_scalars=450015,receiver_ids=ids,actual_output_fault_controls=controls,controls_run=6,
            probe_valid=probe['valid_observation'],source_and_terminal_events_reconstructed=True,physical_images_read=True,
            whole_training_protocol_read=False,Cal_or_export_read=False,reading=dict(path=str(OUT/'actual-window-reading.json'),**record(OUT/'actual-window-reading.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_new_reader_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_dense496_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
