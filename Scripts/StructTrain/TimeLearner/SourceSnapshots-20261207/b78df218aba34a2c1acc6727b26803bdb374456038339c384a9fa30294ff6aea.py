from pathlib import Path
import json,os,subprocess,traceback
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-physical-DATA-tools-only-bb31';expected='4f1f1ffe07114be669e5ef8cc7ba5e2fcfbc6993';env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',PYTHONDONTWRITEBYTECODE='1')
try:
 assert base.is_dir()and not source.exists()
 command=['git','-c','maintenance.auto=false','-c','gc.auto=0','clone','--filter=blob:none','--depth','1','--no-checkout','--branch','codex/timelearner-physical-recognition-data','https://github.com/aicommunity/Nmsdk.git',str(source)]
 r=subprocess.run(command,capture_output=True,timeout=120,env=env,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr.decode(errors='replace')[-1200:]
 def git(*args,data=None):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(source),*args],input=data,stderr=subprocess.PIPE,timeout=120,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
 assert git('rev-parse','HEAD').decode().strip()==expected
 for key,value in [('core.autocrlf','false'),('core.eol','lf'),('core.longpaths','true'),('core.filemode','false')]:git('config',key,value)
 git('sparse-checkout','init','--no-cone');git('sparse-checkout','set','--no-cone','--stdin',data=b'/Scripts/StructTrain/TimeLearner/\n/.gitmodules\n/.gitattributes\n/.gitignore\n');git('checkout','--detach',expected)
 assert (source/'Scripts/StructTrain/TimeLearner/physical_data_projection.py').is_file()
 assert not git('status','--porcelain','--ignore-submodules=all').strip()
 print(json.dumps(dict(prepared=True,source=str(source),root=expected,production_projector_present=True,full_SDK_ready=False,projection_executed=False,task_registered=False,source_Train_restarted=False,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(prepared=False,reason=str(e),traceback=traceback.format_exc(),projection_executed=False,task_registered=False,scientific_verdict=None)))
