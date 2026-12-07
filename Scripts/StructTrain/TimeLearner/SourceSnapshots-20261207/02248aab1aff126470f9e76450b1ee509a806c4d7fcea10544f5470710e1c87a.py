from pathlib import Path
import os,sys,json,hashlib,subprocess,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
job='win8-fast3-retained2-recognition-20261203';D=T/(job+'-controls')
q=json.loads((T/'tl-Fast3-retained2-recognition-prepared-20261203.json').read_bytes())
q['source_root_commit']=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
(D/'request.json').write_text(json.dumps(q,indent=2,allow_nan=False)+'\n','utf8')
assert hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
p=pack_controls(D,'Declare actual recognition of two audited Fast3 2k states; credit completed Classic20k')
p.update(job=job,base=q['base'],actor=q['actor'],python=q['python'],worker_sha256=q['worker_sha256'])
tree=ast.parse((T/'tl-dispatch-closed-native-proof-archives-20261202.py').read_text('utf8'))
node=next(n for n in ast.walk(tree)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='s'for t in n.targets)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Attribute)and n.value.func.attr=='replace'and isinstance(n.value.func.value,ast.Constant))
s=node.value.func.value.value
admission=r'''
import os,time
q=json.loads((C/'request.json').read_bytes())
assert hashlib.sha256((C/'admission-tests.py').read_bytes()).hexdigest()==q['declaration_tests_sha256']
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TIMELEARNER_RECOGNITION_WORKER=str(C/'worker.py'))
t=time.monotonic();tests=subprocess.run([p['python'],'-X','utf8','-B',str(C/'admission-tests.py')],capture_output=True,env=env,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
(C/'admission-tests.stdout.log').write_bytes(tests.stdout);(C/'admission-tests.stderr.log').write_bytes(tests.stderr)
assert tests.returncode==0 and b'Ran 7 tests' in tests.stderr and b'OK' in tests.stderr,tests.stderr[-1500:]
readback=dict(testsRun=7,skipped=0,errors=0,failures=0,wall_seconds=time.monotonic()-t,worker_sha256=q['worker_sha256'],new_Native_calls=0)
(C/'admission-tests-result.json').write_text(json.dumps(readback,indent=2)+'\n','utf8')
'''
s=s.replace("task=dict(kind='timelearner_hidden_python_task'",admission+"\ntask=dict(kind='timelearner_hidden_python_task'")
s=s.replace('maximum_wall_seconds=3600','maximum_wall_seconds=43200').replace('PAYLOAD',repr(p))
ast.parse(s)
r=remote('Fast3-retained2-recognition-20261203-dispatch','8',s,py=p['python']+' -X utf8',timeout=90)
(T/'tl-Fast3-retained2-recognition-20261203-dispatch.json').write_text(json.dumps(dict(request=q,launch=r),indent=2)+'\n','utf8')
print(json.dumps(r))
