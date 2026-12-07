from pathlib import Path
import ctypes as C,json,os,subprocess,sys,traceback
c=Path(sys.argv[1]);spec=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,spec['python_source']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write(c/'queue-owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 with(c/'worker.stdout.log').open('xb')as stdout,(c/'worker.stderr.log').open('xb')as stderr:
  p=subprocess.run([sys.executable,'-B','-X','utf8',str(c/'worker.py'),'--controls',str(c)],cwd=spec['python_source'],stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
 out=Path(spec['output']);result=json.loads((out/'process-result.json').read_bytes());assert result['all_processes_closed'],'native_group_not_closed'
 write(c/'terminal.json',dict(worker_returncode=p.returncode,process_execution=result['execution'],native_returncode=result['returncode'],all_processes_closed=True,native_terminal_present=(out/'terminal.json').is_file(),source_Train_restarted=False,scientific_verdict=None))
 assert p.returncode==0 and result['execution']=='completed'and(out/'terminal.json').is_file(),'same_model_memory20_attempt_failed'
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),source_Train_restarted=False,scientific_verdict=None));raise
