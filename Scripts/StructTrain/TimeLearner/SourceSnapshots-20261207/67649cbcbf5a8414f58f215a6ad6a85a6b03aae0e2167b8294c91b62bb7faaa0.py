from pathlib import Path
import base64,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
c=b/'controls/windows-process-lifetime-ab-dn15';assert not c.exists();c.mkdir()
incoming=json.loads(sys.stdin.buffer.read())
for name,value in incoming.items():
    assert name in ('candidate.py','tests.py','runner.py','request.json')
    (c/name).write_bytes(base64.b64decode(value,validate=True))
request=json.loads((c/'request.json').read_bytes())
for name,expected in request['sources'].items():assert file_record(c/name)['sha256']==expected['sha256']
git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
(c/'.gitattributes').write_bytes(b'* -text\n');git('init','-q');git('config','user.name','TimeLearner worker');git('config','user.email','timelearner@local');git('add','candidate.py','tests.py','runner.py','request.json','.gitattributes');git('commit','-qm','Bind real kernel lifetime regression and whole corrected observer module');git('bundle','create',str(c/'controls.bundle'),'--all')
runtime=json.loads((b/'controls/classic-policy4-primary-audit-dj4/analysis-runtime.json').read_bytes())
runtime['build_flags']=dict(runtime['build_flags'],role='real_Windows_retained_process_handle_lifetime_AB')
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
(c/'runtime.json').write_bytes((json.dumps(runtime,indent=2)+'\n').encode())
results={}
for phase in ('before','after'):
    with _environment({name:runtime['loader_environment'].get(name)for name in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
        result=execute(runtime,['-B',str(c/'runner.py'),str(c),phase],c,c/(phase+'-process'),
                       memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=180,
                       lock_file=c/(phase+'.lock'),cooperative_capture=False)
    checks=json.loads((c/(phase+'-checks.json')).read_bytes())
    assert result['all_processes_closed'] and checks['testsRun']==5 and checks['skipped']==0
    if phase=='after':assert result['returncode']==0 and checks['successful']
    results[phase]=dict(process=result,checks=checks)
r=dict(kind='timelearner_real_Windows_process_identity_lifetime_AB',schema_version=1,
       source_root=request['root_commit'],source_files=request['sources'],results=results,
       controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),
       full_stage10_accepted=False,native_neuron_execution=False,scientific_verdict=None)
(c/'terminal.json').write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(r))
