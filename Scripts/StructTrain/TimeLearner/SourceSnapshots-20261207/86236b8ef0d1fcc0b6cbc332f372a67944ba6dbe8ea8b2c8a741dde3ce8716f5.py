from pathlib import Path
import base64,ctypes as C,hashlib,json,os,subprocess,sys

payload=json.loads(sys.stdin.buffer.read());base=Path('C:/Projects/TimeLearnerWorker')
actor=base/'source-two-sweep-recognition-worker-win-aq6';head='5868b10c8deceec801e60962cadda70e74fb9c1c'
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import context,_kernel,live
def git(*args,cwd=actor):
 return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,
     stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90).decode().strip()
assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all','--untracked-files=all')
accepted=base/'controls/windows-doubled-source-admission-aq3/terminal.json';admission=json.loads(accepted.read_bytes())
assert admission['passed'] and admission['validation']['executed_tests']==20 and not any(admission['validation'][x]for x in ('failures','errors','skipped'))
old=base/'source-two-sweep-recognition-win-aq2/Scripts/StructTrain/TimeLearner/prepare_stopped_baseline.py'
assert old.read_bytes()==(actor/'Scripts/StructTrain/TimeLearner/prepare_stopped_baseline.py').read_bytes()
name='windows-two-sweep-recognition-aq7';control=base/'controls'/name;output=base/'jobs'/name
assert not control.exists() and not output.exists();control.mkdir()
template=payload['matrix_template'];raw=base64.b64decode(template['base64'],validate=True)
assert len(raw)==5948==template['bytes'] and hashlib.sha256(raw).hexdigest()==template['sha256']=='810cd728d2001432d1c89d6413bebd518fbeeb54812da13e8f73c075c83e00cc'
matrix=control/'original-eight-matrix-envelope.json';matrix.write_bytes(raw)
training=base/'controls/windows-branch-count-two-sweeps-g2';audit=base/'controls/windows-two-sweep-primary-audit-ad4'
source=base/'jobs/windows-branch-count-two-sweeps-g2'
request=dict(kind='timelearner_windows_stopped_recognition_study',schema_version=1,job_id=name,python_root=head,
 source_training_spec=file_record(training/'specification.json'),source_audit_spec=file_record(audit/'specification.json'),
 source_native_owner=file_record(source/'train/process/owned-process.json'),source_audit_owner=file_record(audit/'queue-owner.json'),
 template_envelope=file_record(matrix),maximum_wait_seconds=86400,maximum_phase_wall_seconds=9000)
(control/'request.json').write_text(json.dumps(request,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
plan=context(control/'request.json');api,k=_kernel()
native_identity=json.loads(Path(request['source_native_owner']['path']).read_bytes());audit_identity=json.loads(Path(request['source_audit_owner']['path']).read_bytes())
assert native_identity['pid']==21328 and native_identity['creation_filetime']=='134398728342403660' and live(api,k,native_identity)
assert audit_identity['pid']==17604 and audit_identity['creation_filetime']=='134399078813119744' and live(api,k,audit_identity)
target=json.loads((training/'job.json').read_bytes())['configuration']['model']['initial_isi']
assert [x['pattern_isi']for x in json.loads(raw)['job']['trials']if x['label']=='target']==[target]
reference=dict(kind='timelearner_windows_two_sweep_recognition_controls',schema_version=1,source_root=head,
 source_kind='timelearner_closed_doubled_count_training_audit',source_proof='two-sweep-count-training-audit.json',
 matrix_only_template_donor={x:template[x]for x in ('path','sha256','bytes')},template_is_not_the_learned_model=True,
 admission_proof=file_record(accepted),source_admission_tests=20,native_execution_started=False,
 original_native=native_identity,original_primary_owner=audit_identity,whole_plan_complete=False,scientific_verdict=None)
(control/'provenance.json').write_text(json.dumps(reference,indent=2)+'\n',encoding='utf-8')
line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study','supervise',str(control/'request.json')])
launch='@echo off\r\ncd /d "'+str(actor)+'"\r\n'+line+' 1>"'+str(control/'stdout.log')+'" 2>"'+str(control/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n'
(control/'launch.cmd').write_text(launch,encoding='ascii',newline='')
dispatch=(base/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig')
assert 'windows-long-threshold-independent-audit-a2'in dispatch and 'PT5H'in dispatch
dispatch=dispatch.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT36H')
(control/'dispatch.ps1').write_text(dispatch,encoding='utf-8-sig',newline='\n')
(control/'.gitattributes').write_text('* -text\n',encoding='ascii')
git('init','-q',cwd=control);git('config','user.name','TimeLearner Agent',cwd=control);git('config','user.email','timelearner@local',cwd=control)
git('add','-f','.gitattributes','request.json','provenance.json','original-eight-matrix-envelope.json','launch.cmd','dispatch.ps1',cwd=control)
git('commit','-qm','Queue explicit audited two sweep recognition after original Train and primary task closure',cwd=control);commit=git('rev-parse','HEAD',cwd=control)
result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',dispatch],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30,check=True)
task=json.loads(result.stdout.decode('utf-8-sig'));(control/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(queued=True,job=name,source_root=head,controls_commit=commit,request=file_record(control/'request.json'),
 task=task,original_native=native_identity,original_primary_owner=audit_identity,
 original_native_running=live(api,k,native_identity),original_primary_running=live(api,k,audit_identity),
 declared_conditional_outcome='audited budget_exhausted and no completed boundary only',
 six_declared_phases=['baseline-prepare','baseline-native','baseline-audit','threshold-prepare','threshold-native','threshold-audit'],
 maximum_wait_seconds=86400,maximum_phase_wall_seconds=9000,minimum_phase_free_disk_bytes=24*1024**3,
 native_memory_bytes=16*1024**3,native_wall_seconds=7200,source_admission_tests=20,
 native_execution_started=False,original_Train_restarted=False,scientific_verdict=None),allow_nan=False))
