from pathlib import Path,PurePosixPath
import os,sys,json,hashlib,subprocess,tarfile,socket,unittest
b=Path('/home/user/timelearner-refactor');s=b/'source-recorded-terminal-source-a1';cache=Path('/home/user/.cache/nmsdk/history-20261114.git');root='1cac1b0e04dc0a7ce009813b9814c340ade1edd4'
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',PYTHONDONTWRITEBYTECODE='1');sys.dont_write_bytecode=True
def git(p,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(p),*args],env=env,stderr=subprocess.PIPE,timeout=120)
assert not s.exists();git(cache,'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git','refs/heads/codex/timelearner-physical-model-data:refs/remotes/origin/codex/timelearner-physical-model-data');git(cache,'cat-file','-e',root+'^{commit}')
subprocess.run(['git','clone','--shared','--no-checkout',str(cache),str(s)],env=env,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=120)
git(s,'sparse-checkout','init','--cone');git(s,'sparse-checkout','set','Scripts');git(s,'checkout','--detach',root);assert not git(s,'status','--porcelain','--ignore-submodules=all').strip();sys.path.insert(0,str(s))
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request,_fixture_snapshot
from Scripts.StructTrain.TimeLearner import validation
ar=Path('/mnt/nmsdk-structtrain-archive');record=json.loads((ar/'experiments/2026-11-19/native-terminal-portable/production13-console4-a3.json').read_bytes());assert record['production_passed']
archive=resolve(record['primary'],ar);fixture=b/'publications/recorded-terminal-source3-fixture-a1';fixture.mkdir(parents=True,exist_ok=False);files={};manifest=None
prefixes={f'production13/job/worker/tmp/console-native/{topology}-terminal-actual-window5-N1/runs/train/native/':topology for topology in ('classic','branch')}
with tarfile.open(archive,'r:gz') as tar:
 for member in tar:
  assert member.isfile()
  if member.name=='manifest.json':manifest=json.load(tar.extractfile(member));continue
  prefix=next((p for p in prefixes if member.name.startswith(p)),None)
  if prefix is None or PurePosixPath(member.name).suffix not in ('.json','.csv'):continue
  relative=PurePosixPath(member.name[len(prefix):]);assert not relative.is_absolute() and '..' not in relative.parts
  raw=tar.extractfile(member).read();expected=manifest['files'][member.name];assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256']
  target=fixture/prefixes[prefix]/Path(*relative.parts);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);files[target.relative_to(fixture).as_posix()]=dict(member=member.name,bytes=len(raw),sha256=expected['sha256'])
for topology in ('classic','branch'):assert (fixture/topology/'train_stopped_state.json').is_file() and (fixture/topology/'train_stopped_summary.json').is_file()
name='s11-recorded-terminal-source3-elder-a1';repo=b/'requests/recorded-terminal-source3-a1';control=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderRecordedTerminalSource3A1-20261119';control.mkdir(parents=True,exist_ok=False)
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
module='Scripts.StructTrain.TimeLearner.tests.test_recorded_terminal_source';ids=[t.id() for t in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==3
count,fingerprint=validation.fixture_fingerprint(fixture,'**/*.*');bindings={'TIMELEARNER_RECORDED_TERMINAL_SOURCES':str(fixture)}
suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures={'TIMELEARNER_RECORDED_TERMINAL_SOURCES':dict(pattern='**/*.*',files=count,fingerprint=fingerprint)})
validation.preflight(suite,bindings);write(control/'suite.json',suite);write(control/'fixture-origin.json',dict(parent_archive=record['primary'],native_root='893b7344eb8794e5ef981eb133e669b6060e5aa3',files=files,scope='Two real completed terminal restorations; Python source transfer audit only, no new Train/Test classification.',scientific_verdict=None))
operation=dict(kind='python-validation',source=dict(path=str(s),commit=root),suite=dict(path=str(control/'suite.json'),sha256=hashlib.sha256((control/'suite.json').read_bytes()).hexdigest()),fixtures=bindings,fixture_byte_limits=dict(maximum_file_bytes=256*1024**2,maximum_total_bytes=512*1024**2))
request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=root,limits=dict(memory_bytes=2*1024**3,tasks=32,maximum_wall_seconds=1800),disk=dict(minimum_free_bytes=512*1024**2,maximum_output_bytes=512*1024**2),operation=operation)
validate_request(request);_fixture_snapshot(suite,bindings,**operation['fixture_byte_limits']);write(control/'request.json',request)
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(control/'prepare.py').write_bytes(raw);(repo/'.gitattributes').write_text('* -text\n');git(repo,'init','-q');git(repo,'config','user.name','TimeLearner Agent');git(repo,'config','user.email','timelearner@local');git(repo,'add','-f','.');git(repo,'commit','-qm','Verify recorded terminal source transfer against real restored Classic Branch models')
print(json.dumps(dict(prepared=True,started=False,job=name,root=root,source=str(s),request=str(control/'request.json'),controls=git(repo,'rev-parse','HEAD').decode().strip(),fixture_files=count,scientific_verdict=None)))
