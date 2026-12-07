from pathlib import Path
import json,os,shutil,subprocess,sys,traceback,unittest
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,q['source'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(*a):
 r=subprocess.run(['git','-C',str(c),*a],capture_output=True,timeout=120)
 with(out/'git-commands.jsonl').open('a',encoding='utf8')as f:f.write(json.dumps(dict(arguments=a,returncode=r.returncode,stderr=r.stderr.decode(errors='replace')))+'\n')
 assert r.returncode==0,r.stderr.decode(errors='replace');return r.stdout.decode().strip()
lease=registry=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 source=Path(q['source']);before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before)
 assert file_record(source/'Scripts/StructTrain/TimeLearner/prepared_physical_export.py')['sha256']==q['exporter_sha256']
 predecessor=Path(q['prior_controls']);audit=Path(q['accepted_audit']);assert file_record(audit)['sha256']==q['accepted_audit_sha256'];a=load(audit)
 assert a['complete_source_history_audited']and a['all_input_bytes_unchanged']and a['native_evidence']['frozen_model_verified']and not a['training_completed']and a['native_evidence']['metrics']['model_revision']==q['model_revision']
 write(out/'accepted-audit-binding.json',file_record(audit));assert shutil.disk_usage(out).free>q['minimum_free_bytes']+q['preparation_maximum_output_bytes']
 registry=Reservations.open_existing(Path(q['registry']));inputs=Path(q['inputs']);native_out=Path(q['native_output'])
 lease=registry.reserve(q['run_id']+'-prepare',[dict(path=str(p),access=a)for p,a in [(source,'read'),(predecessor,'read'),(Path(q['original_native']),'read'),(c,'write'),(out,'write'),(inputs,'write')]],ttl_seconds=7200,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=q['preparation_maximum_output_bytes']));write(out/'preparation-reservation.json',lease)
 destination=c/'prepared';destination.mkdir();prepare(predecessor,destination,inputs,native_out,q['run_id'],python_source=source)
 spec=load(destination/'specification.json');assert spec['kind']=='timelearner_prepared_physical_export'and spec['source_model_revision']==q['model_revision']and spec['execution_root']=='/home/user/Nmsdk-experiments'
 execution=load(Path(q['original_native'])/'execution.json');assert spec['source_package_sha256']==execution['model_sha256']
 records={str(p):file_record(p)for p in inputs.iterdir()};os.environ['TIMELEARNER_PHYSICAL_EXPORT_CONTROLS']=str(destination)
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_actual_physical_export_paths');result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 test_result=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),successful=result.wasSuccessful(),scope='production path rejection with actual complete Branch export controls; no simulated native model')
 write(out/'path-tests.json',test_result);assert result.wasSuccessful()and result.testsRun==7 and not result.skipped
 assert {str(p):file_record(p)for p in inputs.iterdir()}==records and _source_snapshot(source,q['source_commit'])==before
 git('add','.');git('commit','-qm','Freeze complete actual Branch recognition physical export after7 production path rejection checks')
 write(out/'prepared-controls.json',dict(controls=str(destination),commit=git('rev-parse','HEAD'),specification=file_record(destination/'specification.json'),source_model_revision=q['model_revision'],path_tests=test_result))
 registry.release(lease['token'],note='Complete Branch recognition source and production physical exporter prepared; full source history preserved');lease=None
 write(out/'native-launch.json',dict(stage='actual physical DATA export with native roundtrip; no new Train',native_output=str(native_out)))
 log.flush();os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);os.chdir(source);os.execv(sys.executable,[sys.executable,'-B','-m','Scripts.StructTrain.TimeLearner.prepared_physical_export','--controls',str(destination)])
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Branch export preparation stopped before native; source and incomplete transport retained')
