from pathlib import Path
import os,sys,json,subprocess,copy,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
base=Path('C:/Projects/TimeLearnerWorker');tools=base/'source-cross-platform-recognition-images-a2';sys.path.insert(0,str(tools))
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,_load_source_case
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_diagnostic_evaluation
import Scripts.StructTrain.TimeLearner.windows_process as backend

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
name='windows-elder-baseline8-audit-recovery-a1';out=base/'jobs'/name;controls=base/'controls/elder-baseline8-audit-recovery-a1'
previous=base/'jobs/windows-elder-single-sweep-baseline8-a1'
retained=load(base/'jobs/windows-elder-retained-physical-export-a2/prepared.json');source=Path(retained['source_file']['path'])
envelope_path=base/'jobs/windows-elder-retained-physical-export-a2/restored/elder-single-sweep-baseline8-job.json'

if len(sys.argv)>1 and sys.argv[1]=='audit':
    evidence_paths=[source,envelope_path]+sorted(p for p in (previous/'native').iterdir() if p.is_file())
    before={str(p):file_record(p) for p in evidence_paths};write(out/'evidence-before.json',before)
    assert before[str(source)]==retained['source_file']
    source_case=_load_source_case('diagnostic-evaluate',source)
    envelope=load(envelope_path);job={**envelope['job'],'source_stopped':source_case[0]}
    audit=audit_execution('diagnostic-evaluate',previous/'native',job,source_case)
    write(out/'native-audit.json',audit)
    metrics=audit['metrics'];assert metrics is not None and metrics['validity']=='valid' and audit['frozen_model_verified']
    write(out/'metrics.json',metrics)
    spec,observations=load_diagnostic_evaluation(previous/'native/evaluation.json')
    assert len(observations)==8 and all(o['complete'] and o['valid'] and not o['censored'] and len(o['samples'])==4001 for o in observations)
    rows=[dict(sample_id=o['sample_id'],label=o['label'],spike_count=o['spike_count'],spike_times=o['spike_times'],
               lt_maximum=max(s['lt_potential'] for s in o['samples']),model_before=o['model_before'],model_after=o['model_after'],valid=o['valid'],complete=o['complete']) for o in observations]
    write(out/'observations-readback.json',dict(model_revision=spec['model_revision'],trials=rows,training_completed=False,
                                              source_training_outcome=source_case[0]['training_outcome'],scientific_verdict=None))
    after={str(p):file_record(p) for p in evidence_paths};write(out/'evidence-after.json',after);assert before==after
    sys.exit(0)

assert not out.exists() and not controls.exists()
assert load(base/'jobs/windows-recognition-image-portability11-a2/terminal.json')['regressions_passed']
assert load(previous/'native-process-result.json')['execution']=='completed' and load(previous/'native-process-result.json')['all_processes_closed']
assert load(previous/'audit-process-result.json')['all_processes_closed']
out.mkdir();controls.mkdir();(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
closure=source_closure(tools);assert closure['root']['head']=='72071842c9abcb65d9e177d92c675106ef4e41dd'
write(controls/'scope.json',dict(operation='full production audit and scorer of original eight retained observations',memory_bytes=20*1024**3,
    wall_seconds=3600,tasks=32,native_reexecuted=False,training_reexecuted=False,scientific_verdict=None))
manifest=copy.deepcopy(load(base/'controls/elder-single-sweep-baseline8-a1/python-runtime.json'))
manifest['windows_source_root']=str(tools);manifest['source_closure']=closure;manifest['app_ini']=file_record(controls/'scope.json')
manifest['windows_backend']=file_record(Path(backend.__file__));manifest['build_flags']['windows_backend_sha256']=manifest['windows_backend']['sha256']
manifest['build_flags']['role']='actual_Elder_baseline8_full_retained_evidence_audit_recovery'
manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
write(controls/'python-runtime.json',manifest);(controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n')
def git(*args):return subprocess.check_output(['git','-C',str(controls),*args],creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.PIPE).decode().strip()
git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('config','core.autocrlf','false');git('add','-f','.');git('commit','-qm','Declare full read-only re-audit of actual retained Elder baseline8')
write(out/'controls.json',{'commit':git('rev-parse','HEAD'),'directory':str(controls)})
passed=False
try:
    for key,value in manifest['loader_environment'].items():
        if value is None:os.environ.pop(key,None)
        else:os.environ[key]=value
    result=execute(manifest,['-B','-X','utf8',str(controls/'producer.py'),'audit'],tools,out/'process',memory_bytes=20*1024**3,
                   maximum_processes=32,maximum_wall_seconds=3600,lock_file=base/'locks/worker.lock',cooperative_capture=False)
    write(out/'process-result.json',result)
    assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],result
    assert source_closure(tools)==closure
    passed=True
except Exception as error:
    write(out/'exception.json',{'reason':type(error).__name__+': '+str(error),'traceback':traceback.format_exc()});raise
finally:write(out/'terminal.json',dict(full_retained_baseline8_audit_passed=passed,training_completed=False,
                                    original_failure_preserved=True,native_reexecuted=False,scientific_worker_admitted=False,scientific_verdict=None))
print(json.dumps(dict(job=name,passed=passed,controls=git('rev-parse','HEAD'),metrics=load(out/'metrics.json')['pooled_counts'],scientific_verdict=None)))
