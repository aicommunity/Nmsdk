from pathlib import Path
import sys,json,hashlib,runpy
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
log=(C/'source-restore.log').open('x',encoding='utf8',buffering=1)
with log:
 oldout,olderr=sys.stdout,sys.stderr;sys.stdout=sys.stderr=log
 try:
  assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
  sys.path.insert(0,str(C));from restore import restore_repository
  result=restore_repository(Path(q['actor']),json.loads((C/'projection.json').read_bytes()),C)
  (C/'source-restored.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
 finally:sys.stdout,sys.stderr=oldout,olderr
runpy.run_path(str(C/'producer.py'),run_name='__main__')
