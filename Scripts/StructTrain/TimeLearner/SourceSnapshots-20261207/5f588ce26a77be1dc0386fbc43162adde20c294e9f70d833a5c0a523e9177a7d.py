from pathlib import Path
import base64,datetime,json,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-two-sweep-recognition-worker-win-aq6'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();out=b/'git-transfers/Delay-acceptance-and-Branch-controls-av10';assert not out.exists();out.mkdir();r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),records={})
def git(repo,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],stderr=subprocess.PIPE,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
def xml(name):
 command="$s=New-Object -ComObject Schedule.Service;$s.Connect();$s.GetFolder([string][char]92).GetTask('"+name+"').Xml"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,timeout=20,check=True,creationflags=subprocess.CREATE_NO_WINDOW);return p.stdout.decode('utf-8-sig').strip()
entries=[('preparation',b/'source-preparations/delay-candidate-native-win-av3','TimeLearnerPrepare-delay-candidate-native-win-av3','410892724aaa1ea301547577f4c179f7414c4457'),('build',b/'controls/delay-candidate-native-win-av3','TimeLearner-windows-delay-candidate-native-sdk-build-av3','d24a02604cbcab9993189415cc4a291dad108f7e'),('Branch',b/'controls/windows-branch-matched-duration-holdout-av9','TimeLearner-windows-branch-matched-duration-holdout-av9','f66d12c224628124e953b6cd413e5dc4db3cea15')]
for role,repo,name,initial in entries:
 assert git(repo,'rev-parse','HEAD')==initial;rawxml=xml(name);(repo/'task.xml').write_text(rawxml+'\n',encoding='utf-8',newline='\n')
 files=['task.xml']
 if role in('preparation','Branch'):files.append('launch.cmd')
 if role=='Branch':files.append('dispatch.ps1')
 if role!='build':
  git(repo,'add','--',*files);git(repo,'commit','-m','Preserve exact registered Task definition and launcher without changing the active job')
 else:
  # The source request does not change; capture the registered launcher as a
  # separate committed supplement, leaving the source-controls HEAD pinned.
  supplement=out/'build-task-definition';supplement.mkdir();git(supplement,'init','--initial-branch=codex/build-task-definition');git(supplement,'config','user.name','TimeLearner worker');git(supplement,'config','user.email','timelearner-worker@localhost');(supplement/'task.xml').write_text(rawxml+'\n',encoding='utf-8',newline='\n');(supplement/'source-controls.json').write_text(json.dumps(dict(controls=str(repo),commit=initial,source_root='a303fbacb42e860a6298944151f0674ff447dda3'))+'\n');git(supplement,'add','--','task.xml','source-controls.json');git(supplement,'commit','-m','Capture the exact Task for an immutable SDK build');git(supplement,'bundle','create',str(out/'build-task-definition.bundle'),'--all');r['build_task_definition']=dict(commit=git(supplement,'rev-parse','HEAD'),bundle=file_record(out/'build-task-definition.bundle'),bundle_base64=base64.b64encode((out/'build-task-definition.bundle').read_bytes()).decode())
 bundle=out/(role+'-controls.bundle');git(repo,'bundle','create',str(bundle),'--all');assert bundle.stat().st_size<4*1024**2
 item=dict(initial_controls_commit=initial,sealed_controls_commit=git(repo,'rev-parse','HEAD'),controls=str(repo),bundle=file_record(bundle),bundle_base64=base64.b64encode(bundle.read_bytes()).decode(),task=task(name))
 for leaf in('owner.json','supervisor-owner.json'):
  p=repo/leaf
  if p.is_file():
   identity=json.loads(p.read_bytes());item[leaf]=identity
   try:item[leaf+'_kernel_live']=live(api,k,identity)
   except OSError as e:item[leaf+'_observation_error']=dict(reason=str(e),winerror=e.winerror)
 for leaf in('state.json','orchestration-terminal.json','orchestration-exception.json','terminal.json','exception.json'):
  p=repo/leaf
  if p.is_file()and p.stat().st_size<64000:item[leaf]=json.loads(p.read_bytes())
 r['records'][role]=item
print(json.dumps(r,allow_nan=False))
