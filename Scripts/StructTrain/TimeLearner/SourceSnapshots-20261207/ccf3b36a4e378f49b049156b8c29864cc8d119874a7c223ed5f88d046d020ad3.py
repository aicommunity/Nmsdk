from pathlib import Path
import sys,json,subprocess,os,hashlib,tempfile,shutil,unittest,socket,importlib.util
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
b=Path('/home/user/timelearner-refactor');source=b/'source-physical-data-visual-reports-a1';sha='e2fc67335f62d4b5d33260aaff175dd842cb1617'
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
def git(p,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(p),*args],env=env,stderr=subprocess.PIPE,timeout=120).decode().strip()
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
try:
 assert not source.exists()
 subprocess.run(['git','clone','--depth','1','--filter=blob:none','--no-checkout','--branch','codex/timelearner-terminal-export-boundary','https://github.com/aicommunity/Nmsdk.git',str(source)],env=env,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
 assert git(source,'rev-parse','HEAD')==sha
 git(source,'config','core.autocrlf','false');git(source,'config','gc.auto','0');git(source,'config','maintenance.auto','false');git(source,'sparse-checkout','init','--cone');git(source,'sparse-checkout','set','Scripts');git(source,'checkout','--detach',sha)
 for entry in git(source,'ls-tree','-r','HEAD').splitlines():
  head,path=entry.split('\t',1);mode,kind,oid=head.split()
  if kind=='blob' and Path(path).name in ('.gitignore','.gitattributes','.gitmodules'):git(source,'cat-file','blob',oid)
 assert not git(source,'status','--porcelain','--ignore-submodules=all')
 sys.path.insert(0,str(source))
 from Scripts.StructTrain.TimeLearner.external_archive import resolve
 from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
 from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request,_fixture_snapshot
 from Scripts.StructTrain.TimeLearner import validation
 ar=Path('/mnt/nmsdk-structtrain-archive');catalog=ar/'experiments/2026-11-20/windows-terminal-DATA8/positive-a4.json';record=json.loads(catalog.read_bytes())
 assert record['primary']['sha256']=='cbca7f6f4fd83813dfa1fc7b8fdb265f18ac7303aff0569871557886b0c89663' and record['members']==1455
 fixture=b/'publications/physical-data-visual-reports-fixture-a1';assert not fixture.exists();fixture.mkdir(parents=True)
 with tempfile.TemporaryDirectory(prefix='physical-data-visual-primary-',dir=b/'operations') as d:
  d=Path(d);shutil.copyfile(resolve(record['primary'],ar),d/'primary.tar.xz');shutil.copyfile(resolve(record['bundle_manifest'],ar),d/'bundle.json');proof=restore_native_bundle(d/'bundle.json',d/'restored',compatibility=RETAIN_ALIASES)
  assert proof['archive_members_verified']==1455
  for name in ('original-console-a4/classic/native','recovered-console-a5/branch/native'):
   dst=fixture/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(d/'restored'/name,dst)
 name='s11-physical-data-visual-reports-elder-a1';repo=b/'requests/physical-data-visual-reports-a1';control=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/PhysicalDataVisualReportsA1-20261120';assert not repo.exists();control.mkdir(parents=True)
 module='Scripts.StructTrain.TimeLearner.tests.test_physical_data_visual_reports_native';ids=[x.id() for x in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==3 and not any('_FailedTest' in x for x in ids)
 count,fingerprint=validation.fixture_fingerprint(fixture,'**/*.json');bindings=dict(TIMELEARNER_PHYSICAL_DATA_CONSOLE_PRIMARY=str(fixture));suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures=dict(TIMELEARNER_PHYSICAL_DATA_CONSOLE_PRIMARY=dict(pattern='**/*.json',files=count,fingerprint=fingerprint)))
 validation.preflight(suite,bindings);write(control/'suite.json',suite)
 operation=dict(kind='python-controller-validation',source=dict(path=str(source),commit=sha),suite=dict(path=str(control/'suite.json'),sha256=hashlib.sha256((control/'suite.json').read_bytes()).hexdigest()),fixtures=bindings,fixture_byte_limits=dict(maximum_file_bytes=64*1024**2,maximum_total_bytes=256*1024**2))
 request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=sha,limits=dict(memory_bytes=2*1024**3,tasks=64,maximum_wall_seconds=3600),disk=dict(minimum_free_bytes=2*1024**3,maximum_output_bytes=512*1024**2),operation=operation);validate_request(request);_fixture_snapshot(suite,bindings,**operation['fixture_byte_limits']);write(control/'request.json',request)
 write(control/'fixture-origin.json',dict(catalog=str(catalog),primary=record['primary'],bundle_manifest=record['bundle_manifest'],restored_members=1455,source_native_root='de5287ca0ae54dc1de9334992bec27c527543d6e',source_native_pulse='0cf335ae08347f2d042d7eb3f5d05ef70a55789c',source_rdk='561986e9f336ee5914e2d119de90b005e06f3639',source_model_executions_unchanged=True,compiler_or_runtime_update=False,scope='Existing archived actual Console physical DATA evaluations, Classic and Branch, target+foil each. Strict common scorer and plots; no new model calculation, no training/calibration authority. Generated images retained under owned TMPDIR for visual review. Run only after current native108 and priority Console/scientific work release host slot. Pipeline-run report path needs separate actual pipeline coverage.',scientific_verdict=None))
 raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(control/'prepare.py').write_bytes(raw);(repo/'.gitattributes').write_text('* -text\n');git(repo,'init','-q');git(repo,'config','user.name','TimeLearner Agent');git(repo,'config','user.email','timelearner@local');git(repo,'add','-f','.');git(repo,'commit','-qm','Pin real closed Console DATA primary for common visual report checks')
 print(json.dumps(dict(prepared=True,started=False,source=str(source),source_root=sha,controls=git(repo,'rev-parse','HEAD'),request=str(control/'request.json'),expected_methods=3,fixture_files=count,fixture_fingerprint=fingerprint,python_dependencies={n:importlib.util.find_spec(n) is not None for n in ('matplotlib','PIL','numpy')},scientific_verdict=None)))
except Exception as error:
 print(json.dumps(dict(prepared=False,error_type=type(error).__name__,reason=str(error),scientific_verdict=None)));raise SystemExit(1)
