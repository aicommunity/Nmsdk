from tl_data4_ops_20261206 import *
O=BASE[12]+'/maintenance/Data4Consolidation-20261206-a1/large-grant-protocol-tests-a1'
w=r'''
from pathlib import Path
import sys,os,subprocess,json
B=Path('/home/user/Nmsdk-experiments');A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206';O=Path(OUTPUT);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Jump12-Data4-large-grant-protocol-tests-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
try:
 tmp=O/'tmp';tmp.mkdir();env={**os.environ,'TEMP':str(tmp),'TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1'}
 q=subprocess.run([sys.executable,'-B','-m','unittest','Scripts.StructTrain.TimeLearner.tests.test_archive_batch_publication','-v'],cwd=A,env=env,capture_output=True,timeout=120);(O/'tests.txt').write_bytes(q.stdout+q.stderr);assert q.returncode==0 and b'Ran 3 tests'in q.stderr and b'skipped'not in q.stderr
 write_json_record(O/'result.json',dict(tests=3,passed=3,skipped=0,v1_two_GiB_limit_retained=True,v2_eight_GiB_limit_tested=True,actual_large_payload_publication_pending=True,new_native_calculations=0),output_root=O)
finally:reg.release(lease['token'],note='Versioned grant boundary and exact byte publication tests completed')
'''
x=launch(12,BASE[12]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-large-grant-protocol-tests',memory=512*1024**2,wall=600);save('tl-data4-large-grant-protocol-tests-launch-20261206.json',x);print(json.dumps(x))
