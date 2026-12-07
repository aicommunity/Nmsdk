from tl_remote_api_20261130 import *
import concurrent.futures
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();worker=r'''from pathlib import Path
import ctypes as C,json,sys
D=Path(__file__).resolve().parent;q=json.loads((D/'request.json').read_bytes());log=(D/'worker.log').open('x',encoding='utf8');sys.stdout=log;sys.stderr=log
k=C.WinDLL('kernel32',use_last_error=True);k.GetConsoleWindow.restype=C.c_void_p;before=int(k.GetConsoleWindow()or 0);assert before==0 and Path(sys.executable).name.lower()=='pythonw.exe';result=dict(windowless_launcher=sys.executable,own_console_window_before=before,no_native_model_calls=True)
if q.get('target_owner_record'):
 sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
 api,kernel=_kernel();owner=json.loads(Path(q['target_owner_record']).read_bytes());h=kernel.OpenProcess(0x101000,False,owner['pid'])
 if not h:result['target']=dict(pid=owner['pid'],not_hidden=True,observation_error=C.get_last_error())
 else:
  try:
   if not api.running(h):result['target']=dict(pid=owner['pid'],already_closed=True)
   else:
    actual=api.identity(h);assert actual['creation_filetime']==owner['creation_filetime']and Path(actual['executable'])==Path(owner['executable']);k.AttachConsole.argtypes=[C.c_ulong];k.AttachConsole.restype=C.c_int;k.FreeConsole.restype=C.c_int;k.SetConsoleCtrlHandler.argtypes=[C.c_void_p,C.c_int];k.SetConsoleCtrlHandler.restype=C.c_int;api.check(k.SetConsoleCtrlHandler(None,True))
    if not k.AttachConsole(owner['pid']):result['target']=dict(pid=owner['pid'],identity_verified=True,attach_error=C.get_last_error(),no_process_terminated=True)
    else:
     try:
      hwnd=k.GetConsoleWindow();assert hwnd;u=C.WinDLL('user32',use_last_error=True);u.ShowWindow.argtypes=[C.c_void_p,C.c_int];u.ShowWindow.restype=C.c_int;u.IsWindowVisible.argtypes=[C.c_void_p];u.IsWindowVisible.restype=C.c_int;was_visible=bool(u.IsWindowVisible(hwnd));u.ShowWindow(hwnd,0);assert not u.IsWindowVisible(hwnd);result['target']=dict(pid=owner['pid'],creation_filetime=owner['creation_filetime'],executable=owner['executable'],was_visible=was_visible,window_hidden=True,process_still_running=bool(api.running(h)),no_process_terminated=True)
     finally:api.check(k.FreeConsole())
  finally:kernel.CloseHandle(h)
result['own_console_window_after']=int(k.GetConsoleWindow()or 0);assert result['own_console_window_after']==0
with(D/'result.json').open('x',encoding='utf8')as f:json.dump(result,f,indent=2)
''';ast.parse(worker,feature_version=(3,13));rows=[]
for ip,b,py,actor,target in [('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker/source-generated-catalogue-20261130','C:/Projects/TimeLearnerWorker/controls/classic-nsgen-cap32-robustness-win14-20261130-r3/owner.json'),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker/source-large-observation-calibration-20261130',None)]:
 j='hidden-controller-proof-'+ip+'-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();(D/'worker.py').write_text(worker,'utf8');shutil_copy=None;(D/'start-hidden-python-task.ps1').write_bytes((R/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1').read_bytes());q=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+j,python_executable=py,worker_script=b+'/controls/'+j+'/worker.py',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),working_directory=actor,controller_user='User',maximum_wall_seconds=600,source_root_commit=head,actor=actor,target_owner_record=target);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');p=pack_controls(D,'Verify consoleless Python task; hide only the exactly recorded live controller');p.update(base=b,job=j,python=py);rows.append((ip,p))
s=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD;C=Path(p['base'])/'controls'/p['job'];assert not C.exists();raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];C.mkdir();subprocess.run(['git','init','-q',str(C)],check=True,capture_output=True);subprocess.run(['git','-C',str(C),'index-pack','--stdin'],input=raw,check=True,capture_output=True);subprocess.run(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],check=True,capture_output=True);q=json.loads((C/'request.json').read_bytes());assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];ast.parse((C/'worker.py').read_text('utf8'));r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(C/'start-hidden-python-task.ps1'),'-RequestPath',str(C/'request.json')],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
if r.returncode:raise RuntimeError(r.stderr)
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'hidden-controller-launch-proof-'+ip,ip,s.replace('PAYLOAD',repr(p)),py=p['python']):ip for ip,p in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result()))
  except BaseException as ex:print(fs[f],str(ex))
