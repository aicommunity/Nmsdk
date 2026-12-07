from pathlib import Path
import sys,os,json,copy,subprocess,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
base=Path('C:/Projects/TimeLearnerWorker');source_tools=base/'source-cross-platform-recognition-images-a2';sys.path.insert(0,str(source_tools))
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _load_source_case,validate_job,audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_diagnostic_evaluation
from Scripts.StructTrain.TimeLearner.windows_process import execute
name='windows-elder-frozen-heldout4-a1';out=base/'jobs'/name;controls=base/'controls/elder-frozen-heldout4-a1'
accepted=base/'jobs/windows-elder-fixed-threshold8-a1';retained=load(base/'jobs/windows-elder-retained-physical-export-a2/prepared.json');source=Path(retained['source_file']['path'])
envelope_path=base/(name+'-source-job.json');threshold=.09874840158355691
expected_revision='3e7234958d0539f9ee022580ab6149ea4255cb5536a6c9123e75f226ba9d7985'
mode=sys.argv[1] if len(sys.argv)>1 else 'launch'
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def git(*args):return subprocess.check_output(['git','-C',str(controls),*args],creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.PIPE).decode().strip()
def fixed():
    assert load(accepted/'terminal.json')['actual_fixed_threshold8_passed'] and load(accepted/'audit-process-result.json')['all_processes_closed']
    metrics=load(accepted/'metrics.json');assert metrics['effective_threshold']==threshold and metrics['model_revision']==expected_revision
    assert file_record(source)==retained['source_file']
    return dict(accepted_metrics=file_record(accepted/'metrics.json'),accepted_native_audit=file_record(accepted/'native-audit.json'),source=file_record(source))
def patterns():
    old=load(base/'controls/elder-single-sweep-baseline8-a1/matrix.json')
    declared=[dict(sample_id='seen-target-control',label='target',pattern_isi=[.01,.08,.16,.24])]
    for i,isi in enumerate(([.01,.08,.24,.16],[.01,.16,.24,.08],[.01,.24,.08,.16])):
        declared.append(dict(sample_id='heldout-permutation-'+str(i+1),label='foil',pattern_isi=isi))
    for row in declared:row['pattern_hash']=sha(row['pattern_isi'])
    assert declared[0]['pattern_isi']==next(p['pattern_isi'] for p in old['patterns'] if p['label']=='target')
    seen={p['pattern_hash'] for p in old['patterns']}
    assert declared[0]['pattern_hash'] in seen and all(r['pattern_hash'] not in seen for r in declared[1:])
    assert len({r['pattern_hash'] for r in declared})==4
    return dict(patterns=declared,calibration_matrix_sha256=old['pattern_matrix_sha256'],
        source_matrix_file=file_record(base/'controls/elder-single-sweep-baseline8-a1/matrix.json'),
        generation='three remaining permutations of target inter-pulse intervals; excluded exact calibration/training matrix hashes',
        seen_positive_control=True,unseen_foils=3,independent_training_replicates=0,threshold_reselection=False)
if mode=='prepare':
    before=fixed();case=_load_source_case('diagnostic-evaluate',source);package=case[0];design=load(controls/'patterns.json')
    assert patterns()==design and package['configuration']['model']['initial_isi']==design['patterns'][0]['pattern_isi']
    run_id=name+'/frozen-heldout';trials=[]
    for i,row in enumerate(design['patterns']):
        trials.append(dict(run_id=run_id,trial_id=run_id+'/'+str(i),**row,duration=2.,maximum_samples=4005,
            reset_policy='reset_per_trial',record_threshold_potential=True))
    body=dict(kind='timelearner_native_diagnostic_evaluation_job',schema_version=2,owner_class='NNeuronTimeLearnerBranch',
        implementation_id=package['implementation_id'],source_stopped=package,
        conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),diagnostic_threshold=threshold,
        maximum_model_ticks=sum(4004 for _ in trials),run_id=run_id,coverage_policy='per_trial_windows',
        criterion=dict(id='post_anchor_target_whole_window_foil_v1',anchor='onset',begin_offset=0.,end_offset=None,reject_target_outside_window=True),trials=trials)
    job={**body,'sha256':sha(body)};validate_job('diagnostic-evaluate',job,case)
    envelope=make_envelope(job,source,base);write(envelope_path,envelope)
    write(out/'prepared.json',dict(source_file=file_record(source),job_sha256=job['sha256'],envelope=file_record(envelope_path),
        trials=trials,threshold=threshold,expected_revision=expected_revision,before=before))
    assert fixed()==before;sys.exit(0)
if mode=='audit':
    before=fixed();case=_load_source_case('diagnostic-evaluate',source);job={**load(envelope_path)['job'],'source_stopped':case[0]}
    audit=audit_execution('diagnostic-evaluate',out/'native',job,case)
    assert audit['frozen_model_verified'] and audit['metrics']['validity']=='valid'
    assert audit['metrics']['model_revision']==expected_revision and audit['metrics']['effective_threshold']==threshold
    spec,observations=load_diagnostic_evaluation(out/'native/evaluation.json')
    assert len(observations)==4 and all(o['complete'] and o['valid'] and not o['censored'] and len(o['samples'])==4001 and o['model_before']==o['model_after']==expected_revision for o in observations)
    write(out/'native-audit.json',audit);write(out/'metrics.json',audit['metrics'])
    write(out/'observations-readback.json',dict(model_revision=expected_revision,trials=[dict(sample_id=o['sample_id'],label=o['label'],
        spike_count=o['spike_count'],spike_times=o['spike_times'],stimulus_times=o['stimulus_times'],complete=o['complete'],valid=o['valid']) for o in observations],
        training_completed=False,seen_target_control=True,unseen_foils=3,scientific_verdict=None))
    after=fixed();assert before==after;write(out/'source-before-after.json',dict(before=before,after=after));sys.exit(0)
assert mode=='launch' and not out.exists() and not controls.exists() and not envelope_path.exists()
before=fixed();design=patterns();controls.mkdir();out.mkdir();write(controls/'patterns.json',design)
write(controls/'scope.json',dict(protocol='predeclared_unseen_foil_frozen_evaluation_with_seen_positive_control',
    threshold=threshold,model_revision=expected_revision,train=False,threshold_reselection=False,model_selection=False,
    trials=4,unseen_foils=3,duration=2.,reset_policy='reset_per_trial',frequency_hz=2000,criterion='whole_window_from_onset',
    limitations=['one stopped BudgetExhausted model, no TrainingCertificate','positive target control was seen in calibration','three novel foil permutations only; not a generalization proof over arbitrary patterns'],
    prerequisite=fixed(),scientific_verdict=None))
(controls/'producer.py').write_bytes(Path(__file__).read_bytes())
for role in ('python','native'):
    manifest=copy.deepcopy(load(base/'controls/elder-fixed-threshold8-a1'/(role+'-runtime.json')))
    if role=='python':manifest['app_ini']=file_record(controls/'scope.json')
    manifest['build_flags']['role']='frozen_unseen_foil4_'+role
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    write(controls/(role+'-runtime.json'),manifest)
(controls/'.gitattributes').write_text('* -text\n');git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('add','-f','.');git('commit','-qm','Predeclare three unseen foil permutations and seen positive control at frozen Elder model and threshold')
write(out/'controls.json',dict(commit=git('rev-parse','HEAD'),directory=str(controls)))
write(out/'declaration.json',dict(declared_before_native=True,source=before,patterns=design,threshold=threshold,scientific_verdict=None))
passed=False
try:
    for phase in ('prepare','native','audit'):
        native=phase=='native';manifest=load(controls/('native-runtime.json' if native else 'python-runtime.json'))
        for key,value in manifest['loader_environment'].items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
        arguments=['--timelearner-diagnostic-evaluate',str(envelope_path),'--timelearner-output',str(out/'native')] if native else ['-B','-X','utf8',str(controls/'producer.py'),phase]
        result=execute(manifest,arguments,Path(manifest['executable']['path']).parent if native else source_tools,out/(phase+'-process'),
            memory_bytes=(16 if native else 20)*1024**3,maximum_processes=32,maximum_wall_seconds=3600,lock_file=base/'locks/worker.lock',cooperative_capture=native)
        write(out/(phase+'-process-result.json'),result);assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],result
    assert fixed()==before and patterns()==design;passed=True
except Exception as error:write(out/'exception.json',dict(reason=type(error).__name__+': '+str(error),traceback=traceback.format_exc()));raise
finally:write(out/'terminal.json',dict(frozen_heldout4_passed=passed,training_completed=False,unseen_foils=3,seen_target_control=True,threshold_reselected=False,scientific_worker_admitted=False,scientific_verdict=None))
print(json.dumps(dict(job=name,passed=passed,controls=git('rev-parse','HEAD'),counts=load(out/'metrics.json')['pooled_counts'],scientific_verdict=None)))
