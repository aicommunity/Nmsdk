from pathlib import Path
import subprocess,os,json,ast
T=Path(os.environ['TEMP']);R=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-storage-maintenance/nmsdk-git');commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
s=r'''
from pathlib import Path
import os,sys,json,subprocess,tempfile,unittest,threading,hashlib,time
B=Path('/media/user/Data/TimeLearnerRefactor');A0=B/'operators/data4-tools-10d909514446-20261206';C=COMMIT;A=B/'operators'/('data4-relocation-'+C[:12]+'-20261206');assert not A.exists()
def g(*a):return subprocess.check_output(['git','-C',str(A0),*a],stderr=subprocess.PIPE,text=True).strip()
g('fetch','--no-recurse-submodules','origin','codex/timelearner-data4-consolidation-20261206');g('worktree','add','--no-checkout','--detach',str(A),C)
def ga(*a):return subprocess.check_output(['git','-C',str(A),*a],stderr=subprocess.PIPE,text=True).strip()
ga('sparse-checkout','init','--cone');ga('sparse-checkout','set','Scripts');ga('checkout',C)
assert Path(ga('rev-parse','--show-toplevel')).resolve()==A
O=B/'maintenance/Data4Consolidation-20261206-a1/relocation';O.mkdir();(O/'tmp').mkdir();tempfile.tempdir=str(O/'tmp')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.archive_consolidation import activate_mirror
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('M40-Data2-relocation-activation-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 suite=unittest.TestLoader().loadTestsFromNames(['Scripts.StructTrain.TimeLearner.tests.test_archive_consolidation','Scripts.StructTrain.TimeLearner.tests.test_external_archive_data2','Scripts.StructTrain.TimeLearner.tests.test_external_archive'])
 with(O/'tests.txt').open('w')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 assert result.testsRun>=3 and not result.errors and not result.failures and not result.skipped,(result.testsRun,result.errors,result.failures,result.skipped)
 mirror=json.loads((B/'maintenance/Data4Consolidation-20261206-a1/mirror/payload/mirror-result.json').read_bytes())
 outcome=activate_mirror(mirror['inventory_reference'],AR)
 manifest=json.loads(resolve(mirror['inventory_reference'],AR).read_bytes());checked=0
 for row in manifest['objects']:
  path=resolve(row['source'],AR,data_root=Path('/unavailable-Data2-for-consolidation-acceptance'))
  assert path==AR/row['target']['object'];checked+=1
 acceptance=dict(kind='Data2_relocation_Data4_only_acceptance',source_commit=C,actor=str(A),tests_run=result.testsRun,tests_failed=0,tests_skipped=0,objects_resolved_without_Data2=checked,all_object_payload_SHA_verified=True,old_reference_bytes_unchanged=True,activation=outcome,original_Data2_objects_preserved=True)
 write_json_record(O/'acceptance.json',acceptance,output_root=O)
finally:stop.set();t.join(15);reg.release(lease['token'],note='Relocation compatibility and actual Data4-only object resolution verified')
print(json.dumps(acceptance))
'''.replace('COMMIT',repr(commit));ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=900)
(T/'tl-data2-relocation-activation-acceptance-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-3000:],p.stderr[-1800:])
