from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,importlib.util,json,os,shutil,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());sdk=Path(d['sdk']);b=Path(d['base'])
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment,audit_junit
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.native_characterization import audit_execution as audit_probe_execution
from Scripts.StructTrain.TimeLearner.probe_reports import _read_probe_data
from Scripts.StructTrain.TimeLearner.trial_response_comparison import _delta
from Scripts.StructTrain.TimeLearner.prepared_count_training import run as train
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
    with Path(p).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(stage):
    tmp=c/'state.new';tmp.write_bytes((json.dumps(dict(stage=stage,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None),indent=2)+'\n').encode());os.replace(tmp,c/'state.json')
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
def task(name):
    code="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-"+name+"');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count}|ConvertTo-Json -Compress"
    p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],capture_output=True,check=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
    return json.loads(p.stdout.decode('utf-8-sig'))
def run_native(runtime,mode,job,output,seconds):
    output.mkdir();state(output.name)
    assert shutil.disk_usage(b).free>=18*1024**3
    with _environment({k:runtime['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
        result=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-'+mode,str(job),
            '--timelearner-output',str(output/'native')],Path(runtime['executable']['path']).parent,output/'process',
            memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=seconds,
            lock_file=b/'locks/worker.lock',cooperative_capture=True)
    write(output/'process-result.json',result)
    assert result['execution']=='completed' and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured'
    return read(output/'native/initial-state.json')
try:
    api=_Windows();kernel=C.WinDLL('kernel32');kernel.GetCurrentProcess.restype=C.c_void_p
    write(c/'owner.json',dict(pid=os.getpid(),**api.identity(kernel.GetCurrentProcess())))
    assert file_record(c/'supervisor.py')['sha256']==d['supervisor_sha256']
    assert all(file_record(Path(r['path']))==r for r in d['bound_files'])
    helper=module('matched_count_build_helpers',sdk/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/sdk-build.py')
    checks=module('matched_count_closed_checks',sdk/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py')
    start=time.monotonic();gate=Path(d['full_native_gate']);state('waiting_for_same_full_native114_to_close')
    while True:
        assert not(c/'cancel.request').exists(),'cancelled_without_restarting_original_jobs'
        assert time.monotonic()-start<14400,'native114_wait_budget_exhausted'
        terminal=gate/'terminal.json'
        if terminal.exists():
            assert read(terminal)['native_checks_passed'],'full_native114_failed_original_preserved'
            process=read(gate/'native-gate/process/result.json');assert process['execution']=='completed' and process['all_processes_closed']
            ids=read(Path(d['full_native_cohort']))['expected_test_ids'];assert len(ids)==len(set(ids))==114
            junit=audit_junit(gate/'native-gate/native.xml',ids);assert junit['assertion_status']=='passed' and junit['observed']==114
            closed=checks.verify_original_kernel(read(gate/'native-gate/process/owned-process.json'))
            t=task(gate.name)
            if t['instances']==0:
                assert t['last_result']==0
                write(c/'native114-admission.json',dict(terminal=file_record(terminal),process=process,JUnit=junit,kernel=closed,task=t,
                    original_build_accepted=False,separate_artifact_audit_passed=True,scientific_verdict=None));break
        time.sleep(20)
    runtime=read(c/'runtime.json');old_runtime=read(c/'baseline-runtime.json')
    assert source_closure(sdk)==runtime['source_closure']
    assert source_closure(Path(d['baseline_sdk']))==old_runtime['source_closure']
    import gzip
    with gzip.open(Path(d['runtime_inventory']),'rb') as stream:inventory=json.load(stream)
    assert helper.inventory(Path(runtime['executable']['path']).parent)==inventory
    memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
    assert memory.available_physical>=18*1024**3 and shutil.disk_usage(b).free>=24*1024**3
    out=Path(d['preflight_output']);assert not out.exists();out.mkdir()
    baseline=read(Path(d['baseline_initial']))
    initial=run_native(runtime,'preflight',c/'job.json',out/'initial-preflight',900)
    write(out/'initial-preflight/audit.json',audit_execution('preflight',out/'initial-preflight/native',read(c/'job.json')))
    assert initial['identity']==baseline['identity'] and initial['parameters']==baseline['parameters']
    control=run_native(runtime,'preflight',c/'factor-job.json',out/'factor-preflight',900)
    write(out/'factor-preflight/audit.json',audit_execution('preflight',out/'factor-preflight/native',read(c/'factor-job.json')))
    factor=read(c/'factor-job.json');assert control['parameters'][0]['synapses']==2
    assert len(control['identity']['model']['nodes'])>len(initial['identity']['model']['nodes'])
    selected=[i for i,item in enumerate(factor['configuration']['model']['inputs']) if item['synapses']==2]
    assert selected==[0,1,2,3] and all(control['parameters'][i]['synapses']==2 for i in selected)
    comparisons=[]
    for index in range(4):
        job=c/'references'/('input-'+str(index)+'.json');readbacks=[]
        for label,r in [('old',old_runtime),('new',runtime)]:
            folder=out/('reference-'+str(index)+'-'+label);native_initial=run_native(r,'probe',job,folder,900)
            audit=audit_probe_execution(folder/'native');write(folder/'audit.json',audit)
            execution=read(folder/'native/execution.json');assert execution['execution']=='completed' and audit['observation_complete']
            assert native_initial['identity']==baseline['identity'] and native_initial['parameters']==baseline['parameters']
            trace=folder/'native/probe_trial_1.csv'
            packet,packet_audit,observation,specification,frequency,samples,channels,quality=_read_probe_data(
                folder/'native/probe_trial_1.json',trace,allow_incomplete=True)
            assert observation['complete'] and quality['recorded_window_complete'] and samples
            readbacks.append((packet,samples,file_record(trace)))
        (before,left,left_record),(after,right,right_record)=readbacks
        difference=_delta([[s['time'],s['stimulus'],*s['soma']] for s in left],
                          [[s['time'],s['stimulus'],*s['soma']] for s in right])
        assert difference is not None and difference<=1e-12
        le=before['observation']['stimuli'];ri=after['observation']['stimuli']
        assert le==ri and len(le)==4
        comparisons.append(dict(input_index=index,old_trace=left_record,new_trace=right_record,samples=len(left),
            maximum_absolute_sample_difference=difference,actual_stimuli_preserved=True,
            initial_graph_and_parameters_preserved=True,scientific_training_or_measurement_certificate=False))
    assert all(file_record(Path(r['path']))==r for r in d['bound_files'])
    assert source_closure(sdk)==runtime['source_closure'] and helper.inventory(Path(runtime['executable']['path']).parent)==inventory
    write(c/'physical-preflight-admission.json',dict(initial_model_revision=initial['identity']['sha256'],initial_nodes=14,
        factor_control_nodes=len(control['identity']['model']['nodes']),factor_control_input_indices=selected,
        initial_reference_comparisons=comparisons,training_reference_capture_not_replaced=True,
        mathematical_case_and_budget_unchanged=True,condition_fingerprint=d['condition_fingerprint'],scientific_verdict=None))
    state('running_single_new_matched_M4_count_Train');train(c)
    terminal=read(Path(d['training_output'])/'terminal.json')
    assert terminal['execution']=='completed' and terminal['full_primary_audit_complete'] is False
    write(c/'terminal.json',dict(execution='completed',actual_matched_Train_closed=True,
        training_outcome=terminal['training_outcome'],completed_boundary=terminal['completed_boundary'],
        full_primary_audit_pending=True,classification_pending=True,scientific_verdict=None))
    state('closed_Train_requires_full_primary_audit_and_actual_recognition')
except BaseException as error:
    write(c/'exception.json',dict(reason=str(error),traceback=traceback.format_exc(),original_Train_not_restarted=True,scientific_verdict=None));raise
