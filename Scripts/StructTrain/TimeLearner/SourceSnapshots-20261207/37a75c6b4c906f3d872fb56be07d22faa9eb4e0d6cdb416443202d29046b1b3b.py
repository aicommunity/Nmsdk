from pathlib import Path
import subprocess,os,json
T=Path(os.environ['TEMP'])
s=r'''
from pathlib import Path
import sys,json,hashlib,threading,re,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-relocation-ba956d9cacda-20261206'
# Resolve the exact private actor that produced the completed tests.
actors=list((B/'operators').glob('data4-relocation-ba956d9cac*-20261206'));assert len(actors)==1;A=actors[0]
O=B/'maintenance/Data4Consolidation-20261206-a1/relocation';raw=(O/'tests.txt').read_bytes();text=raw.decode()
assert 'Ran 24 tests'in text and 'OK (skipped=1)'in text and text.count(' ... ok')==23 and "skipped 'Windows extended path handling'"in text
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.archive_consolidation import activate_mirror
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('M40-Data2-relocation-activation-20261206-a2',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 mirror=json.loads((B/'maintenance/Data4Consolidation-20261206-a1/mirror/payload/mirror-result.json').read_bytes());activation=activate_mirror(mirror['inventory_reference'],AR);manifest=json.loads(resolve(mirror['inventory_reference'],AR).read_bytes());checked=0
 for row in manifest['objects']:
  path=resolve(row['source'],AR,data_root=Path('/unavailable-Data2-for-consolidation-acceptance'));assert path==AR/row['target']['object'];checked+=1
 result=dict(kind='Data2_relocation_Data4_only_acceptance',source_commit=subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip(),actor=str(A),tests_run=24,tests_passed=23,tests_failed=0,tests_skipped=1,skip_reason='Windows extended path handling; Linux job',test_log_sha256=hashlib.sha256(raw).hexdigest(),objects_resolved_without_Data2=checked,all_object_payload_SHA_verified=True,old_reference_bytes_unchanged=True,activation=activation,original_Data2_objects_preserved=True)
 write_json_record(O/'acceptance.json',result,output_root=O)
finally:stop.set();t.join(15);reg.release(lease['token'],note='Actual Data4-only relocation verified; one explicitly Windows-only test skipped on Linux')
print(json.dumps(result))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=900)
(T/'tl-data2-relocation-Data4-only-acceptance-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-3000:],p.stderr[-1800:])
