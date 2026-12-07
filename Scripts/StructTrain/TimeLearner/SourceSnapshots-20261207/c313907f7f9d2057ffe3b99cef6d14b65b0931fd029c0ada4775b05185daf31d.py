from pathlib import Path
import ast, copy, hashlib, json, os, shutil, subprocess, sys, traceback
try:
    b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-measured-count-native-win-a3'
    head='80330fc51c4713c7bd1936be98e43ec0217b2337';sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.prepared_count_training import matched_count_job,factor_control_job
    from Scripts.StructTrain.TimeLearner.native_characterization import prepare_job
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
    from Scripts.StructTrain.TimeLearner.pipeline_condition import _semantic
    from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
    env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
    def git(root,*a):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(root),*a],stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    assert git(sdk,'rev-parse','HEAD')==head and not git(sdk,'status','--porcelain','--ignore-submodules=all')
    prior=b/'controls/windows-branch-measured-count-M4-a2'
    failure=json.loads((prior/'exception.json').read_bytes());assert failure['reason']=='windows_backend_changed'
    assert not (b/'jobs/windows-branch-measured-count-M4-a2/train').exists()
    original_declaration=b/'controls/windows-branch-measured-count-comparison-a1'
    declared=json.loads((original_declaration/'comparison-declaration.json').read_bytes())
    job=json.loads((original_declaration/'job.json').read_bytes());factor=factor_control_job(job)
    old=b/'controls/windows-branch-count-m4-a3';baseline=json.loads((old/'specification.json').read_bytes())
    original=Path(baseline['original_job']['path']);assert file_record(original)==baseline['original_job']
    assert job==matched_count_job(json.loads(original.read_bytes()),job['configuration']['run_id'],maximum_synapses=128)
    assert job['sha256']==declared['new_job_sha256'] and job['configuration']['model']['branch'] and len(job['configuration']['model']['inputs'])==4
    validate_job('train',job);validate_job('preflight',factor)
    old_initial=Path(baseline['output'])/'preflight/native/initial-state.json';initial=json.loads(old_initial.read_bytes())
    assert initial['identity']['sha256']==declared['initial_model_revision_expected']=='ab751ba723852917588b694d156f1d8c9033b8b0a0ec7b8e93faacec0d747dc4'
    assert len(initial['identity']['model']['nodes'])==14
    audit=b/'jobs/windows-measured-count-native-closed-build-audit-a2';proof=json.loads((audit/'audit.json').read_bytes())
    assert json.loads((audit/'terminal.json').read_bytes())['audit_passed'] and proof['source_commit']==head
    assert source_closure(sdk)==proof['source_closure'] and not proof['original_build_accepted']
    runtime=json.loads((b/'jobs/windows-measured-count-native114-a3/runtime.json').read_bytes())
    runtime_root=Path(runtime['executable']['path']).parent
    assert file_record(runtime_root/'NeuroModelerConsole.exe')==proof['targets']['NeuroModelerConsole.exe']
    runtime['executable']=file_record(runtime_root/'NeuroModelerConsole.exe')
    runtime['build_flags']=dict(runtime['build_flags'],role='matched_M4_measured_count_training_after_explicit_native_admission')
    runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
    old_runtime=json.loads((old/'runtime.json').read_bytes());baseline_original=copy.deepcopy(old_runtime)
    assert source_closure(Path(baseline['sdk_source']))==old_runtime['source_closure']
    old_runtime['windows_backend']=file_record(sdk/'Scripts/StructTrain/TimeLearner/windows_process.py')
    old_runtime['build_flags']=dict(old_runtime['build_flags'],windows_backend_sha256=old_runtime['windows_backend']['sha256'])
    old_runtime['runtime_identity']=runtime_content_identity(old_runtime);old_runtime['runtime_fingerprint']=digest_json(old_runtime['runtime_identity'])
    assert all(old_runtime[k]==baseline_original[k] for k in ('executable','app_ini','source_closure','resolved_libraries','compiler','loader_environment'))
    assert shutil.disk_usage(b).free>24*1024**3
    name='windows-branch-measured-count-M4-a3';c=b/'controls'/name;output=b/'jobs'/name
    assert not c.exists() and not output.exists();c.mkdir();(c/'references').mkdir()
    def write(p,v):
        with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
    write(c/'job.json',job);write(c/'factor-job.json',factor);write(c/'runtime.json',runtime);write(c/'baseline-runtime.json',old_runtime);write(c/'baseline-original-runtime.json',baseline_original)
    jobs=[]
    for i in range(4):
        probe=prepare_job(job,i,job['configuration']['run_id']+'/initial-reference/input'+str(i),maximum_wall_seconds=900)
        write(c/'references'/('input-'+str(i)+'.json'),probe)
        jobs.append(file_record(c/'references'/('input-'+str(i)+'.json')))
    omitted=[];semantic=_semantic({k:v for k,v in job.items() if k!='sha256'},omitted)
    payloads=dict(algorithm=dict(implementation_id=job['implementation_id'],owner_class=job['owner_class'],
            native_runtime_content=runtime['runtime_identity']),model_spec=dict(declaration=semantic['configuration']['model']),
        storage_profiles=dict(archives=semantic['profile_archives']),
        initial_state=dict(policy='declared_cold_model',model=semantic['configuration']['model']),
        training_plan=dict(complete_declaration=semantic),
        input_data=dict(initial_isi=job['configuration']['model']['initial_isi'],sample_id=job['configuration']['sample_id']),
        presentation_protocol=dict(training=semantic['configuration'],preflight='cold_native_whole_burst_each_input_not_training_reference_replacement'),
        calibration_spec=dict(selected=False,downstream_protocol='separate_real_threshold_confirmation_if_stopped'),
        evaluation_spec=dict(configured_in_this_training_attempt=False,downstream_declared_separately=True),
        execution_policy=dict(calculate_mode=job['calculate_mode'],structure_build_mode=job['structure_build_mode'],
            maximum_model_ticks=job['maximum_model_ticks'],maximum_wall_seconds=job['configuration']['maximum_wall_seconds'],
            native_wall_seconds=39600),
        randomness_spec=dict(stimulus_profile=job['configuration']['stimulus_profile'],independent_seed_replicates_attested=False))
    artifacts={k:artifact(k,v) for k,v in payloads.items()}
    condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{k:v['sha256'] for k,v in artifacts.items()})
    artifact_map={v['sha256']:v for v in artifacts.values()};assert ConditionSpec.loads(condition.dumps())==condition
    assert set(condition.resolve(artifact_map))==set(payloads)
    binding=dict(kind='timelearner_standalone_count_comparison_condition',schema_version=1,
        condition=condition.to_object(),condition_fingerprint=condition.fingerprint,artifacts=artifact_map,
        omitted_metadata_paths=omitted,declaration_only=True,effective_native_admission_pending=True,
        managed_pipeline_binding_not_claimed=True,scientific_verdict=None)
    write(c/'condition.json',binding)
    specification=dict(kind='timelearner_matched_count_training',schema_version=1,python_source=str(sdk),python_root=head,
        sdk_source=str(sdk),original_job=file_record(original),job_file=file_record(c/'job.json'),
        factor_job_file=file_record(c/'factor-job.json'),run_id=job['configuration']['run_id'],maximum_synapses=128,
        output=str(output),worker_sha256=file_record(sdk/'Scripts/StructTrain/TimeLearner/prepared_count_training.py')['sha256'],
        native_memory_bytes=16*1024**3,native_wall_seconds=39600,preflight_wall_seconds=900,
        minimum_free_bytes=10*1024**3,maximum_output_bytes=8*1024**3)
    write(c/'specification.json',specification)
    worker=r'''from pathlib import Path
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
'''
    ast.parse(worker)
    # The generated program must contain actual newline constants, not a literal backslash-n.
    for node in ast.walk(ast.parse(worker)):
        if isinstance(node,ast.keyword) and node.arg=='newline':assert node.value.value=='\n'
    (c/'supervisor.py').write_bytes(worker.encode())
    bound=[file_record(p) for p in (c/'job.json',c/'factor-job.json',c/'runtime.json',c/'baseline-runtime.json',
        c/'specification.json',c/'condition.json',c/'baseline-original-runtime.json',original,old_initial,*[Path(r['path']) for r in jobs])]
    orchestration=dict(kind='timelearner_matched_measured_count_M4_queued_experiment',schema_version=1,
        base=str(b),sdk=str(sdk),source_root=head,baseline_sdk=baseline['sdk_source'],baseline_initial=str(old_initial),
        full_native_gate=str(b/'jobs/windows-measured-count-native114-a3'),
        full_native_cohort=str(b/'controls/measured-count-native114-win-a3/cohort.json'),
        runtime_inventory=str(audit/'runtime-files.json.gz'),preflight_output=str(b/'jobs'/(name+'-admission')),
        training_output=str(output),bound_files=bound,supervisor_sha256=file_record(c/'supervisor.py')['sha256'],
        condition_fingerprint=condition.fingerprint,scientific_verdict=None)
    write(c/'orchestration.json',orchestration)
    (c/'prepare.py').write_bytes(Path(__file__).read_bytes());(c/'.gitattributes').write_bytes(b'* -text\n')
    line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)])
    (c/'launch.cmd').write_bytes(('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n').encode('ascii'))
    git(c,'init','-q');git(c,'config','user.name','TimeLearner Agent');git(c,'config','user.email','timelearner@local')
    git(c,'add','-f','.');git(c,'commit','-qm','Queue same-budget measured-count Branch M4 after native114, graph and actual reference controls')
    # Use the existing hidden ScheduledTask launcher; no detached SSH child is relied on.
    text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig')
    assert 'windows-long-threshold-independent-audit-a2'in text
    text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT18H')
    (c/'dispatch.ps1').write_bytes(text.encode('utf-8-sig'))
    p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,
        timeout=30,creationflags=subprocess.CREATE_NO_WINDOW);assert p.returncode==0
    task=json.loads(p.stdout.decode('utf-8-sig'));write(c/'dispatch.json',task)
    print(json.dumps(dict(queued=True,job=name,controls=str(c),controls_commit=git(c,'rev-parse','HEAD'),task=task,
        source_root=head,new_job_sha256=job['sha256'],condition_fingerprint=condition.fingerprint,
        reference_probe_jobs=len(jobs),gate_native114_required=True,graph_and_Ns2_required=True,
        old_new_initial_reference_traces_required=True,initial_revision_expected=initial['identity']['sha256'],
        mathematical_configuration_unchanged=True,original_jobs_not_restarted=True,
        training_started=False,training_only_after_all_admission_checks=True,original_a2_failure_retained='windows_backend_changed before old reference process',baseline_CPP_and_resources_unchanged=True,baseline_operational_backend_explicitly_rebound=True,scientific_verdict=None)))
except BaseException as error:
    print(json.dumps(dict(queued=False,reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None)))
