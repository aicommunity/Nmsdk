from pathlib import Path
import base64,hashlib,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-delay-connected-fixture-native-win-ax3'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();op=b/'archive-transfers/Delay-complete-proof-ax47';assert task('TimeLearnerArchive-Delay-proof-ax47')['instances']==0
assert not live(api,k,json.loads((op/'owner.json').read_bytes()))
t=json.loads((op/'terminal.json').read_bytes());assert t['execution']=='completed';record=t['archive'];assert record['members']==2195
r=dict(kind='timelearner_closed_Delay_native_primary_transport',schema_version=1,record=record,files={})
for leaf,key in [('primary.tar.xz','archive'),('bundle.json','bundle')]:
 raw=(op/'package'/leaf).read_bytes();assert len(raw)==record[key]['size']and hashlib.sha256(raw).hexdigest()==record[key]['sha256'];r['files'][leaf]=dict(bytes=len(raw),sha256=record[key]['sha256'],base64=base64.b64encode(raw).decode())
print(json.dumps(r,allow_nan=False))
