from pathlib import Path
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
