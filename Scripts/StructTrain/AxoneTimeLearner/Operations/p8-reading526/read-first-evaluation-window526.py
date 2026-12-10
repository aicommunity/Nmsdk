"""Read the first actual closed525 Test window; no Native/model replay."""
import ast
import copy
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
import zlib

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(SDK))
OWN=C/'p8-reading526-source-01'
OUT=D/'Reviews/p8-Evaluation526-window0-01'
JOB=C/'p8-reading526-job-01'
PRIMARY=D/'NativeChecks/p8-evaluation525-span25-r01-seq-01'
WINDOW=PRIMARY/'native-gate/native/P8ScientificEvaluation'
STORE=PRIMARY/'native-gate/native/P8ScientificEvaluationStore'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_reading526_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_reading526_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return ref(path)


def declaration():
    helper.declaration();own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_reading526_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_actual_Evaluation526_window_reading',schema_version=1,actual_parent_attempt='p8-evaluation525-span25-r01-seq-01',
        expected_native_pid=11484,expected_native_creation_filetime='134414038362443504',
        expected_native_job='Local\\TimeLearner-e87b0270-0bc5-4166-b51c-5fff80f37403',
        closed_window='IndependentTest_0',phase='IndependentTest',ordinal=0,receivers=1,frequency_hz=20000,samples=30001,expected_scalars=450015,
        actual_native_frame_fault_controls=3,models_allowed=False,compiler_allowed=False,native_replay_allowed=False,
        threshold_selection_allowed=False,whole_Evaluation_accepted=False,full_P8_accepted=False,maximum_wait_seconds=28800,
        maximum_output_bytes=64*MIB,limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=36000)),'published_scope')
    path=C/'p8-evaluation522-source-01/run-frozen-evaluation522.py'
    need(path.read_bytes()==blob('3e94b4e6f63b53f3fe71db4375005401aca20ca3',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-evaluation522/run-frozen-evaluation522.py'),'actual522_source')
    parent=load('P8_reading523_actual522',path);context=parent.declaration()
    return own,p,parent,context


def wait_first_window(seconds):
    deadline=time.monotonic()+seconds
    while True:
        if (WINDOW/'IndependentTest_0.json.zlib').is_file():return
        closed=C/'p8-evaluation525-owner-01/result.json'
        if closed.is_file():
            need(read(closed)['complete'] is True,'parent_failed_before_first_Test_no_replay_authority')
        need(time.monotonic()<deadline,'first_closed_window_wait_exhausted_no_replay_authority');time.sleep(2)


def native_identity(parent):
    manifest=read(D/'Reviews/p8-longwall-runtime519-01/runtime.json')
    identity=read(PRIMARY/'native-gate/process/owned-process.json');claim=read(PRIMARY/'first-native-claim.json')
    need(identity['pid']==11484 and identity['creation_filetime']=='134414038362443504' and
        identity['job_name']=='Local\\TimeLearner-e87b0270-0bc5-4166-b51c-5fff80f37403' and
        identity['runtime_fingerprint']==claim['runtime_fingerprint']==manifest['runtime_fingerprint']==
        'c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c' and
        claim['producer_root']=='b81a3f9680be278387da34bae8a3e42479b817a8' and claim['Train_allowed'] is claim['Cal_allowed'] is
        claim['automatic_native_retry_allowed'] is False,'exact_actual525_Runtime_and_first_claim')
    global_claim=D/'PrimaryClaims/P8PostCalEvaluation'/claim['physical_execution_sha256']/'first-native-claim.json'
    need(record(global_claim)==record(PRIMARY/'first-native-claim.json'),'same_permanent_physical_claim')
    spec=read(PRIMARY/'gate-specification.json');request=read(PRIMARY/'native-gate/process/request.json')
    need(spec['expected_test_ids']==[parent.ID] and spec['data_inputs']==claim['data_inputs'] and request['runtime']==manifest and
        request['maximum_wall_seconds']==159600 and spec['maximum_wall_seconds']==159600,'actual_one_frozen_Evaluation_request')
    for row in spec['data_inputs']:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'same_actual_Evaluation_inputs')
    result=PRIMARY/'native-gate/process/result.json';observation=dict(expected_identity=identity,first_claim=ref(global_claim),whole_Evaluation_accepted=False)
    if result.is_file():
        closed=read(result);need(closed['all_processes_closed'] is True and
            closed['process_times']['creation_filetime']==identity['creation_filetime'] and closed['job_name']==identity['job_name'],
            'actual_closed_Native_required');observation['closed_result']=closed
    else:
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
        opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
        handle=opening(0x1000|0x100000,False,identity['pid']);need(bool(handle),'current_Native_handle_required')
        try:
            actual=windows.identity(handle);need(actual['creation_filetime']==identity['creation_filetime'],'native_pid_reused')
            status=windows.wait(handle,0);need(status in (0,258),'actual_native_handle')
            observation.update(actual_identity=actual,handle_signaled=status==0)
        finally:windows.close(handle)
    return observation


def reader_context():
    entry=C/'p8-cal511-source-01/read-continued-cal511.py'
    need(entry.read_bytes()==blob('c40bc350c19ba28b208547184c21db12dce86cdb',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-cal511/read-continued-cal511.py'),'qualified_full_helper_context')
    context=load('P8_reading523_helpers511',entry);context.declaration();context.reader_context()
    sys.path.insert(0,str(OWN));return load('p8_scientific_evaluation_reading',OWN/'p8_scientific_evaluation_reading.py')


def closed_json(path):
    from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import strict_json
    need(4<Path(path).stat().st_size<=MIB,'closed_window_metadata_bound');raw=Path(path).read_bytes()
    maximum=int.from_bytes(raw[:4],'big');need(0<maximum<=MIB,'uncompressed_metadata_bound')
    decoder=zlib.decompressobj();decoded=decoder.decompress(raw[4:],maximum+1)
    need(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and len(decoded)==maximum,'complete_window_metadata')
    return strict_json(decoded)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_replayed=False,
        threshold_selected=False,whole_Evaluation_accepted=False,full_P8_accepted=False)
    try:
        own,p,parent,context=declaration();wait_first_window(p['maximum_wait_seconds'])
        _,_,current,runtime,policy,retained,binding,lifecycle,limits,request=context
        condition,provenance,data,physical,manifest=parent.frozen_inputs(current,runtime,policy,retained,binding,lifecycle,request)
        save(OUT/'native-identity.json',native_identity(parent));module=reader_context()
        def exact_input(key):
            row=condition['input_records'][key];path=retained.OLD_INPUTS/row['workspace_path']
            need(record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_original_Test_input');return path.read_bytes()
        source=request.strict(exact_input('evaluation'));request.evaluation.validate(source,exact_input('panel'),exact_input('corpus'))
        freeze=read(parent.CAL/'evaluation-freeze.json');path=WINDOW/'IndependentTest_0.json.zlib';before=record(path);entry=closed_json(path)
        stream=module.EvaluationStream(source,freeze);reading=stream.consume(WINDOW,STORE,entry)
        need(reading['scalars']==p['expected_scalars'] and reading['samples']==p['samples'],'full_actual_window')
        from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import values
        packet=values(STORE,entry['window_reference']);faults=[]
        for key in ('time','soma','lt_potential'):
            changed=copy.deepcopy(packet);frame=changed[1]['native']['samples'][0]
            if key=='soma':frame[key][0]+=1.
            else:frame[key]+=.1 if key=='time' else 1.
            try:module.evaluate_window(WINDOW,entry,changed,source,freeze,'IndependentTest',0)
            except ValueError as error:faults.append(dict(field=key,rejected=True,reason=str(error)))
            else:raise ValueError('P8_reading526_mutated_actual_native_frame_accepted_'+key)
        need(record(path)==before and len(faults)==3,'original_closed_window_unchanged')
        save(OUT/'actual-window-reading.json',dict(complete=True,reading=reading,controls=faults,closed_window=ref(path),
            accepted_parent=provenance,original_inputs_unchanged=True,whole_Evaluation_accepted=False))
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_window_independently_read=True,
            dense_scalars=reading['scalars'],all_native_frames=reading['samples'],actual_frame_corruptions_rejected=3,
            actual_reading=ref(OUT/'actual-window-reading.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_independent_reading');OUT.mkdir(exist_ok=False)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_reading526_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=4*GIB,
        maximum_processes=16,maximum_wall_seconds=36000) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
