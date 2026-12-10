"""Qualify actual closed Cal0 while510 calculates subsequent windows.

Every dense scalar is compared to the full native frame capture. No model,
compiler, replay, threshold selection or whole-Cal acceptance occurs here.
"""
import ast
import copy
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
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
OWN=C/'p8-cal513-source-01'
OUT=D/'Reviews/p8-Cal513-window0-01'
JOB=C/'p8-cal513-job-01'
PRIMARY=D/'NativeChecks/p8-cal510-span25-r01-seq-01'
WINDOW=PRIMARY/'native-gate/native/P8ScientificCalContinuation'
STORE=PRIMARY/'native-gate/native/P8ScientificCalStore'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_Cal513_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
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
    need(own['kind']=='axone_P8_cal513_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_actual_Cal513_window_reading',schema_version=1,actual_parent_attempt='p8-cal510-span25-r01-seq-01',
        closed_window='cal0',phase='Characterization',ordinal=0,receivers=1,frequency_hz=20000,samples=30001,expected_scalars=450015,
        actual_native_frame_fault_controls=3,requires_closed512_reader_refusal=True,models_allowed=False,compiler_allowed=False,native_replay_allowed=False,
        threshold_selection_allowed=False,whole_Cal_accepted=False,full_P8_accepted=False,maximum_output_bytes=64*MIB,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    negative=read(C/'p8-cal512-job-01/result.json');negative_owner=read(D/'Reviews/p8-Cal512-window0-01/owner.json')
    refusal=D/'Reviews/p8-Cal512-window0-01/verification.json';error=read(refusal)
    need(negative==negative_owner and negative['execution']=='process_error' and negative['returncode']==1 and negative['validity']=='valid' and
        negative['all_processes_closed'] is True and negative['descendants_terminated'] is False and
        negative['process_times']['creation_filetime']=='134413865372042451' and negative['process_times']['exit_filetime']=='134413865373045348' and
        negative['job_name']=='Local\\AxoneWorker-5ed19fcc-f8b2-4f3a-b991-decc8476c23e' and
        record(refusal)==dict(bytes=650,sha256='6b09804210150853a11ea6adea5e4984f5e398a71bf4bd8fa0e1f11ef252449a') and
        error['complete'] is False and error['finished'] is True and error['models_executed'] is error['native_replayed'] is False and
        "UnboundLocalError: cannot access local variable 'declaration'" in error['error'],'actual_closed512_loader_refusal_preserved')
    entry=C/'p8-cal511-source-01/read-continued-cal511.py'
    need(entry.read_bytes()==blob('c40bc350c19ba28b208547184c21db12dce86cdb',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-cal511/read-continued-cal511.py'),'complete511_reader_context')
    reader=load('P8_Cal513_source511',entry);source,_,retained,policy,lifecycle,_=reader.declaration()
    need(source['root_commit']=='c40bc350c19ba28b208547184c21db12dce86cdb' and
        source['bin_commit']=='f5268b2a60f81017d350c4392012169e730f85a7','published_full_context')
    manifest=retained.artifact_ready(lifecycle)
    condition,rest,_,_,_,_=retained.retained_training(lifecycle,policy)
    return own,p,reader,condition,rest,manifest


def native_identity():
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    identity=read(PRIMARY/'native-gate/process/owned-process.json')
    need(identity['pid']==3808 and identity['creation_filetime']=='134413856905328770' and
        identity['job_name']=='Local\\TimeLearner-625d02b4-5f7f-46d6-8e63-dffd32b32e0b' and
        identity['runtime_fingerprint']=='8ac2cb1013b10420c77243cd03cf9a247dc2a78023e245abd6a21c7956ddb610','exact_actual510_identity')
    handle=opening(0x1000|0x100000,False,identity['pid']);observation=dict(expected_identity=identity,whole_Cal_accepted=False)
    if handle:
        try:
            actual=windows.identity(handle);need(actual['creation_filetime']==identity['creation_filetime'],'native_pid_reused')
            status=windows.wait(handle,0);need(status in (0,258),'actual_native_handle')
            observation.update(actual_identity=actual,handle_signaled=status==0)
        finally:windows.close(handle)
    else:
        closed=read(PRIMARY/'native-gate/process/result.json')
        need(closed['all_processes_closed'] is True and closed['process_times']['creation_filetime']==identity['creation_filetime'],
            'actual_closed_result_required_no_PID_inference');observation['closed_result']=closed
    return observation


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_replayed=False,
        threshold_selected=False,whole_Cal_accepted=False,full_P8_accepted=False)
    try:
        own,p,reader,condition,rest,manifest=declaration();save(OUT/'native-identity.json',native_identity());reader.reader_context()
        from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import audit_window,strict_json
        from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import values
        from p8_scientific_dense_reading import read_window,same_events
        from p8_streaming_calibration_reading import requests,feature,threshold
        path=WINDOW/'cal-window0.json.zlib';need(4<path.stat().st_size<=MIB,'completed_window_metadata')
        raw=path.read_bytes();declared=int.from_bytes(raw[:4],'big');need(0<declared<=MIB,'bounded_declared_json')
        decoder=zlib.decompressobj();decoded=decoder.decompress(raw[4:],declared+1)
        need(len(decoded)==declared and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'closed_window_qcompress')
        entry=strict_json(decoded);need(entry['ordinal']==0 and entry['phase']=='Characterization' and entry['capture_complete'] is True,
            'actual_closed_first_Cal_window')
        q=requests(condition['calibration_declaration'],'Characterization',0);reference=entry['window_reference']
        storage=audit_window(STORE,reference,requests=q,phase='Characterization',ordinal=0)
        need(storage['calibration_loadable'] is True,'full_actual_native_window_loadable')
        packet=values(STORE,reference);ids=[r['receiver_id'] for r in condition['training_binding']['receiver_targets']]
        need(ids==['R01'] and len(packet)==2 and packet[0]['tree_before']==packet[0]['tree_after']==rest['final_tree_identity'] and
            packet[0]['bindings']==rest['bindings'] and packet[1]['physical']['model_before']==packet[1]['physical']['model_after']==rest['receivers'][0]['model'],
            'window_uses_exact_accepted_Train_physics')
        protected={str(path):record(path),str(WINDOW/entry['traces']['dense']['path']):record(WINDOW/entry['traces']['dense']['path']),
            str(STORE/'store.json'):record(STORE/'store.json')}
        rows=list((STORE/reference).iterdir());need(len(rows)<=32 and all(v.is_file() for v in rows),'flat_complete_window')
        for item in rows:protected[str(item)]=record(item)
        declaration_file=read(STORE/reference/'manifest.json')['declaration']['file'];protected[str(STORE/declaration_file)]=record(STORE/declaration_file)
        frames=[packet[1]['native']['samples']];checked=read_window(WINDOW,entry['traces'],ids,q[0]['source_ticks'],native_frames=frames)
        need(checked['samples']==30001 and checked['scalars']==450015 and checked['every_native_frame_compared'] is True,'all_dense_native_scalars')
        same_events(checked['source_events'],packet[0]['source_events']);physical=packet[1]['physical']
        need(len(physical['terminal_events'])==4,'all_four_paths')
        for actual,saved in zip(checked['receivers'][0]['terminal_events'],physical['terminal_events']):same_events(actual,saved)
        same_events(checked['receivers'][0]['neuron_events'],physical['neuron_events'])
        measured=feature(packet[1]['native'],q[0]);actual_threshold,_=threshold(physical['model_before'])
        controls=[]
        for field in ('time','soma','lt_potential'):
            bad=[list(frames[0])];bad[0][1000]=copy.deepcopy(bad[0][1000])
            if field=='soma':bad[0][1000][field][0]+=1.
            else:bad[0][1000][field]+=1.
            try:read_window(WINDOW,entry['traces'],ids,q[0]['source_ticks'],native_frames=bad)
            except ValueError as error:
                need(str(error)=='p8_scientific_dense_native_frame_scalar_disagreement','precise_actual_frame_fault_rejection');controls.append(field)
            else:raise ValueError('P8_Cal513_corrupted_native_frame_accepted')
        for name,value in protected.items():need(record(name)==value,'closed_window_changed_during_reading')
        save(OUT/'actual-Cal-window-reading.json',dict(complete=True,storage=storage,dense=checked,actual_threshold=actual_threshold,
            characterization_feature=measured,actual_native_frame_controls_rejected=controls,immutable_inputs=protected,
            source_runtime_fingerprint=manifest['runtime_fingerprint'],whole_Cal_accepted=False))
        need(sum(v.stat().st_size for v in OUT.iterdir() if v.is_file())<=p['maximum_output_bytes'],'output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],windows=1,
            full_native_frames=30001,dense_scalars=450015,every_native_frame_compared=True,actual_native_frame_controls_rejected=len(controls),
            actual_tree_and_receiver_images_equal_verified_Train=True,whole_Cal_provenance_attested=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_closed_window_reading');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_Cal513_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
