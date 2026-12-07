from pathlib import Path
import json,os,subprocess,sys,traceback
def main():
 spec=json.loads(Path(sys.argv[1]).read_bytes());b=Path(spec['base']);out=Path(spec['output']);out.mkdir(exist_ok=False)
 def emit(name,value):(out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
 try:
  phase=spec['console'];emit('console-started.json',phase)
  with (out/'console-controller.log').open('xb') as log:code=subprocess.call(['/usr/bin/python3','-B','-m','Scripts.StructTrain.TimeLearner.owned_python_job','run',phase['request']],cwd=phase['source'],env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
  root=Path(phase['output']);record=json.loads((root/'worker/validation/result.json').read_bytes());terminal=json.loads((root/'worker/terminal.json').read_bytes());process=json.loads((root/'controller-result.json').read_bytes());cases=list((root/'worker/tmp/console-native').glob('*/result.json'))
  assert code==0 and terminal['operation_passed'] and process['execution']=='completed' and process['all_processes_closed'] and record['assertion_status']=='passed' and record['executed_tests']==2 and not record['failures'] and not record['errors'] and not record['skipped'] and len(cases)==16
  emit('console16-accepted.json',dict(record=record,process=process,cases=16,scientific_verdict=None))
  phase=spec['science'];emit('science-started.json',phase)
  with (out/'science-controller.log').open('xb') as log:code=subprocess.call(['/usr/bin/python3','-B','-m','Scripts.StructTrain.TimeLearner.native_data_checks','run',phase['request']],cwd=phase['source'],env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
  emit('terminal.json',dict(science_controller_returncode=code,scientific_verdict=None,source_model_required_before_Test=True,whole_plan_complete=False))
  return 0 if code==0 else 2
 except BaseException as error:
  emit('exception.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));return 2
if __name__=='__main__':raise SystemExit(main())
