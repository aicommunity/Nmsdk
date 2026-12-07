from pathlib import Path
import os,sys,json,copy,subprocess,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
base=Path('C:/Projects/TimeLearnerWorker');tools=base/'source-cross-platform-recognition-images-a2';sys.path.insert(0,str(tools))
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope
from Scripts.StructTrain.TimeLearner.stock_stopped_evaluation import job_for
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _load_source_case,validate_job,audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_diagnostic_evaluation
import Scripts.StructTrain.TimeLearner.windows_process as backend

name='windows-elder-fixed-threshold8-a1';out=base/'jobs'/name;controls=base/'controls/elder-fixed-threshold8-a1'
baseline=base/'jobs/windows-elder-single-sweep-baseline8-a1';recovery=base/'jobs/windows-elder-baseline8-audit-recovery-a1'
retained=load(base/'jobs/windows-elder-retained-physical-export-a2/prepared.json');source=Path(retained['source_file']['path'])
envelope_path=base/(name+'-source-job.json')
threshold=0.09874840158355691

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def git(*args):return subprocess.check_output(['git','-C',str(controls),*args],creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.PIPE).decode().strip()
def facts():
    spec=load(baseline/'native/evaluation.json');rows=[];records=[]
    for trial in spec['trials']:
        path=baseline/'native'/trial['observation'];o=load(path)
        assert all(o[k]==trial[k] for k in ('sample_id','label','trial_id','pattern_hash'))
        assert o['complete'] and o['valid'] and not o['censored'] and len(o['samples'])==4001 and o['spike_count']==0
        assert o['model_before']==o['model_after']==spec['model_revision']
        rows.append(dict(sample_id=o['sample_id'],label=o['label'],lt_maximum=max(s['lt_potential'] for s in o['samples'])))
        records.append(file_record(path))
    target=next(r['lt_maximum'] for r in rows if r['label']=='target');lower=max(r['lt_maximum'] for r in rows if r['label']=='foil' and r['lt_maximum']<target)
    assert len(rows)==8 and sum(r['label']=='target' for r in rows)==1 and threshold==lower+(target-lower)/2
    return dict(threshold=threshold,rule='midpoint_of_target_maximum_and_highest_strictly_lower_foil_maximum',
        source_model_revision=spec['model_revision'],rows=rows,retained_observations=records,
        nonspiking_proxy=dict(TP=1,FN=0,FP=sum(r['lt_maximum']>=threshold for r in rows if r['label']=='foil'),TN=sum(r['lt_maximum']<threshold for r in rows if r['label']=='foil')),
        calibrated=False,classification_assessed=False,protocol='historical_same_matrix',scientific_verdict=None)

mode=sys.argv[1] if len(sys.argv)>1 else 'declare'
if mode=='prepare':
    source_case=_load_source_case('diagnostic-evaluate',source);package=source_case[0]
    descriptor=dict(name=name,model_revision=package['model_revision'],topology='Branch',initial_threshold=100.)
    job=job_for(descriptor,package,load(base/'controls/elder-single-sweep-baseline8-a1/matrix.json'),diagnostic_threshold=threshold,duration=2.,reset_policy='reset_per_trial')
    validate_job('diagnostic-evaluate',job,source_case)
    assert job['schema_version']==2 and job['diagnostic_threshold']==threshold and len(job['trials'])==8
    envelope=make_envelope(job,source,base);write(envelope_path,envelope)
    write(out/'prepared.json',dict(source_file=file_record(source),job_sha256=job['sha256'],envelope=file_record(envelope_path),threshold=threshold,trials=job['trials'],scientific_verdict=None))
    sys.exit(0)
if mode=='audit':
    before=dict(source=file_record(source),baseline_trials=[file_record(Path(v['path'])) for v in load(controls/'hypothesis.json')['retained_observations']])
    source_case=_load_source_case('diagnostic-evaluate',source);envelope=load(envelope_path);job={**envelope['job'],'source_stopped':source_case[0]}
    audit=audit_execution('diagnostic-evaluate',out/'native',job,source_case);write(out/'native-audit.json',audit)
    assert audit['frozen_model_verified'] and audit['metrics']['validity']=='valid';write(out/'metrics.json',audit['metrics'])
    spec,observations=load_diagnostic_evaluation(out/'native/evaluation.json')
    assert len(observations)==8 and all(o['complete'] and o['valid'] and not o['censored'] and len(o['samples'])==4001 for o in observations)
    write(out/'observations-readback.json',dict(model_revision=spec['model_revision'],trials=[dict(sample_id=o['sample_id'],label=o['label'],spike_count=o['spike_count'],spike_times=o['spike_times'],model_before=o['model_before'],model_after=o['model_after'],complete=o['complete'],valid=o['valid']) for o in observations],training_completed=False,scientific_verdict=None))
    after=dict(source=file_record(source),baseline_trials=[file_record(Path(v['path'])) for v in load(controls/'hypothesis.json')['retained_observations']]);assert before==after
    write(out/'source-before-after.json',dict(before=before,after=after));sys.exit(0)

closure=source_closure(tools);assert closure['root']['head']=='72071842c9abcb65d9e177d92c675106ef4e41dd'
if mode=='declare':
    assert not out.exists() and not controls.exists() and not envelope_path.exists()
    assert load(baseline/'native-process-result.json')['all_processes_closed']
    hypothesis=facts();assert hypothesis['nonspiking_proxy']==dict(TP=1,FN=0,FP=1,TN=6)
    controls.mkdir();out.mkdir();write(controls/'hypothesis.json',hypothesis)
    write(controls/'scope.json',dict(protocol='historical_same_matrix',threshold=threshold,train=False,
        trials=8,duration=2.,reset_policy='reset_per_trial',frequency_hz=2000,criterion='onset_whole_window',
        source_model_revision=hypothesis['source_model_revision'],conversion='identity',
        memory_bytes=dict(prepare=20*1024**3,native=16*1024**3,audit=20*1024**3),phase_wall_seconds=3600,
        prerequisite='original full baseline8 audit must pass before any preparation/native execution',scientific_verdict=None))
    python_manifest=copy.deepcopy(load(base/'controls/elder-single-sweep-baseline8-a1/python-runtime.json'))
    python_manifest['windows_source_root']=str(tools);python_manifest['source_closure']=closure
    python_manifest['app_ini']=file_record(controls/'scope.json');python_manifest['windows_backend']=file_record(Path(backend.__file__))
    python_manifest['build_flags']['windows_backend_sha256']=python_manifest['windows_backend']['sha256'];python_manifest['build_flags']['role']='declared_Elder_fixed_threshold_full_source_prepare_and_audit'
    python_manifest['runtime_identity']=runtime_content_identity(python_manifest);python_manifest['runtime_fingerprint']=digest_json(python_manifest['runtime_identity'])
    native_manifest=copy.deepcopy(load(base/'controls/elder-single-sweep-baseline8-a1/native-runtime.json'))
    native_manifest['windows_backend']=file_record(Path(backend.__file__));native_manifest['build_flags']['windows_backend_sha256']=native_manifest['windows_backend']['sha256']
    native_manifest['build_flags']['backend_actor_root']=closure['root']['head'];native_manifest['build_flags']['role']='actual_Elder_same_matrix_fixed_threshold8'
    native_manifest['runtime_identity']=runtime_content_identity(native_manifest);native_manifest['runtime_fingerprint']=digest_json(native_manifest['runtime_identity'])
    write(controls/'python-runtime.json',python_manifest);write(controls/'native-runtime.json',native_manifest)
    (controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n')
    git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('config','core.autocrlf','false');git('add','-f','.');git('commit','-qm','Declare one fixed Same-Matrix threshold candidate for the actual recovered Elder model')
    write(out/'controls.json',dict(commit=git('rev-parse','HEAD'),directory=str(controls)))
    write(out/'declaration.json',dict(ready_for_launch_after_baseline_audit=True,native_started=False,threshold=threshold,scientific_verdict=None))
    print(json.dumps(dict(declared=True,controls=git('rev-parse','HEAD'),threshold=threshold,proxy=hypothesis['nonspiking_proxy'],native_started=False)));sys.exit(0)

assert mode=='launch' and sorted(p.name for p in out.iterdir())==['controls.json','declaration.json']
assert load(recovery/'terminal.json')['full_retained_baseline8_audit_passed']
assert load(recovery/'process-result.json')['all_processes_closed'] and load(recovery/'metrics.json')['validity']=='valid'
assert load(base/'jobs/windows-recognition-image-portability11-a2/terminal.json')['regressions_passed']
assert facts()==load(controls/'hypothesis.json') and file_record(source)==retained['source_file']
assert not git('status','--porcelain','--untracked-files=all')
(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
with (out/'launch-intent.json').open('x',encoding='utf-8') as stream:json.dump(dict(controls=git('rev-parse','HEAD'),threshold=threshold,scientific_verdict=None),stream)
passed=False
try:
    for phase in ('prepare','native','audit'):
        native=phase=='native';manifest=load(controls/('native-runtime.json' if native else 'python-runtime.json'))
        for key,value in manifest['loader_environment'].items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
        arguments=['--timelearner-diagnostic-evaluate',str(envelope_path),'--timelearner-output',str(out/'native')] if native else ['-B','-X','utf8',str(controls/'producer.py'),phase]
        cwd=Path(manifest['executable']['path']).parent if native else tools
        result=execute(manifest,arguments,cwd,out/(phase+'-process'),memory_bytes=(16 if native else 20)*1024**3,
            maximum_processes=32,maximum_wall_seconds=3600,lock_file=base/'locks/worker.lock',cooperative_capture=native)
        write(out/(phase+'-process-result.json'),result)
        assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],result
    assert source_closure(tools)==closure and facts()==load(controls/'hypothesis.json')
    passed=True
except Exception as error:write(out/'exception.json',dict(reason=type(error).__name__+': '+str(error),traceback=traceback.format_exc()));raise
finally:write(out/'terminal.json',dict(actual_fixed_threshold8_passed=passed,training_completed=False,
    independent_evaluation=False,original_failures_preserved=True,scientific_worker_admitted=False,scientific_verdict=None))
print(json.dumps(dict(job=name,passed=passed,controls=git('rev-parse','HEAD'),counts=load(out/'metrics.json')['pooled_counts'],scientific_verdict=None)))
