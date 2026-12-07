from pathlib import Path
import sys,os,json,uuid,subprocess,unittest,traceback
sys.dont_write_bytecode=True;actor=Path('/home/user/Nmsdk-operators/shared-archive-fr413');sys.path.insert(0,str(actor));head='e308d7d8fc2113b5af03501e8cff500443619480'
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record
if len(sys.argv)>1 and sys.argv[1]=='child':
 r=store(Path(sys.argv[2]),Path(sys.argv[3]));Path(sys.argv[4]).write_bytes((json.dumps(r,indent=2)+chr(10)).encode());sys.exit(0)
out=Path('/home/user/Nmsdk-experiments/shared-archive-production-validation-fr414');out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
try:
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');before=_source_snapshot(actor,head);write(out/'source-before.json',before);rows=[]
 from Scripts.StructTrain.TimeLearner.tests.test_external_archive import ExternalArchiveTest
 names=sorted(n for n in dir(ExternalArchiveTest)if n.startswith('test_')and not getattr(getattr(ExternalArchiveTest,n),'__unittest_skip__',False));write(out/'declared-unit-IDs.json',[ExternalArchiveTest(n).id()for n in names]);r=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.TestSuite(ExternalArchiveTest(n)for n in names));assert r.wasSuccessful()and r.testsRun==len(names)and not r.skipped
 for i in range(3):
  p=out/('source-'+str(i)+'.json');p.write_bytes((json.dumps(dict(kind='owned_production_shared_archive_validation',case=i,nonce=str(uuid.uuid4())))+chr(10)).encode());record=store(p,nas);assert resolve(record,nas).read_bytes()==p.read_bytes();assert store(p,nas)==record;rows.append(dict(case=i,source=file_record(p),record=record,duplicate_store_equal=True))
 p=out/'source-race.json';p.write_bytes((json.dumps(dict(kind='owned_concurrent_shared_archive_validation',nonce=str(uuid.uuid4())))+chr(10)).encode());children=[]
 for i in range(2):children.append(subprocess.Popen([sys.executable,'-B',__file__,'child',str(p),str(nas),str(out/('race-'+str(i)+'.json'))],stdout=subprocess.PIPE,stderr=subprocess.PIPE))
 closed=[]
 for child in children:
  stdout,stderr=child.communicate(timeout=60);closed.append(dict(returncode=child.returncode,stdout=stdout.decode(),stderr=stderr.decode()))
 write(out/'concurrent-processes.json',closed);assert all(x['returncode']==0 for x in closed);left=load(out/'race-0.json');assert left==load(out/'race-1.json')and resolve(left,nas).read_bytes()==p.read_bytes();assert _source_snapshot(actor,head)==before
 write(out/'analysis.json',dict(kind='timelearner_production_archive_CIFS_readback_validation',schema_version=1,operator_root=head,archive_path=str(nas),original_baseline_CIFS_failures=3,baseline_after_cleanup_bytes_valid=True,unit_test_ids=[ExternalArchiveTest(n).id()for n in names],unit_tests=len(names),unit_tests_failures=0,unit_tests_skips=0,production_fresh_stores=3,production_duplicate_stores=3,concurrent_same_content_writers=2,all_returned_references_fully_resolved_and_hashed=True,original_source_bytes_preserved=True,corrupt_object_rejection_verified_in_private_fixture=True,source_namespace_unchanged=True,native_matrices_not_repeated=True,native_training_not_modified=True,rows=rows,concurrent_record=left,scientific_verdict=None))
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and p!=out/'worker.log'};files['worker.py']=Path(__file__);packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);cat=dict(kind='timelearner_shared_archive_production_CIFS_fix_validation',schema_version=1,objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=store(out/'analysis.json',nas),operator_root=head,unit_tests=len(names),fresh_stores=3,duplicate_stores=3,concurrent_writers=2,all_resolved_bytes_equal=True,corrupt_fixture_rejected=True,native_or_scientific_calculations_not_repeated=True,scientific_verdict=None);cp=nas/'experiments/2026-11-27/Shared-archive-CIFS-fix-validation-fr414.json';write(cp,cat);write(out/'terminal.json',dict(execution='completed',catalog=file_record(cp),unit_tests=len(names),scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
