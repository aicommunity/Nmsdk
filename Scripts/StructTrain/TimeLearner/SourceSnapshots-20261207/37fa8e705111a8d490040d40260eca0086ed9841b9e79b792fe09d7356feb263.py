from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,traceback,unittest
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes())
out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
lease=registry=None
def write(name,value):
 (out/name).write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
def git(root,*args,input=None):
 r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(root),*args],input=input,capture_output=True)
 if r.returncode:raise RuntimeError(json.dumps(dict(args=args,returncode=r.returncode,stdout=r.stdout.decode(errors='replace')[-3000:],stderr=r.stderr.decode(errors='replace')[-3000:])))
 return r.stdout
try:
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 sdk=Path('/home/user/Nmsdk');source=Path(q['source']);assert not source.exists()
 initial=(git(sdk,'rev-parse','HEAD'),git(sdk,'status','--porcelain','--untracked-files=all','--ignore-submodules=all'))
 git(sdk,'bundle','verify',str(c/'source.bundle'))
 git(sdk,'fetch',str(c/'source.bundle'),'refs/heads/codex/timelearner-stopped-pipeline-source-20261128:refs/heads/codex/stopped-admission-fr849')
 git(sdk,'worktree','add','--detach','--no-checkout',str(source),q['source_commit'])
 assert Path(git(source,'rev-parse','--show-toplevel').decode().strip())==source
 git(source,'sparse-checkout','init','--no-cone')
 git(source,'sparse-checkout','set','--no-cone','--stdin',input=(c/'patterns.txt').read_bytes())
 git(source,'checkout','--detach',q['source_commit'])
 assert not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
 assert initial==(git(sdk,'rev-parse','HEAD'),git(sdk,'status','--porcelain','--untracked-files=all','--ignore-submodules=all'))
 assert (source/'Scripts/StructTrain/TimeLearner/stopped_pipeline_source.py').is_file()
 write('source-prepared.json',dict(source=str(source),commit=q['source_commit'],original_SDK_unchanged=True))
 sys.path.insert(0,str(source))
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
 from Scripts.StructTrain.TimeLearner.external_archive import store
 before=_source_snapshot(source,q['source_commit']);write('source-before.json',before)
 assert shutil.disk_usage(out).free>40*1024**3
 registry=Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
 lease=registry.reserve('stopped-admission-fr849',[dict(path=str(p),access=a)for p,a in[(source,'read'),(Path(q['primary']),'read'),(c,'read'),(out,'write')]],ttl_seconds=3000,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=1024**3));write('reservation.json',lease)
 os.environ['TIMELEARNER_STOPPED_PIPELINE_PRIMARY']=q['primary']
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_stopped_pipeline_source')
 with (out/'tests.log').open('x',buffering=1)as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 record=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),details=dict(failures=[(str(t),e)for t,e in result.failures],errors=[(str(t),e)for t,e in result.errors]),actual_primary=q['primary'],new_Train=False)
 write('tests.json',record)
 assert (record['tests'],record['failures'],record['errors'],record['skipped'])==(8,0,0,0)
 assert _source_snapshot(source,q['source_commit'])==before;write('source-after.json',before)
 records=loaded_process_files(os.getpid(),Path(sys.executable));write('loaded-files.json',records)
 copies=out/'loaded-bytes';copies.mkdir()
 for r in records:
  p=Path(r['path']);assert file_record(p)==r;target=copies/r['sha256']
  if not target.exists():shutil.copyfile(p,target)
  check=file_record(target);assert(check['size'],check['sha256'])==(r['size'],r['sha256'])
 write('terminal.json',dict(execution='completed',validity='valid',tests=8,full_closed_Branch_Rs_primary_reaudited=True,source_commit=q['source_commit'],source=q['source'],new_Train=False,native_export_import_or_classification_verified=False,whole_stage_accepted=False,scientific_verdict=None))
except BaseException as error:
 write('failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Stopped-Train admission tests closed; no model calculation or recognition verdict')
