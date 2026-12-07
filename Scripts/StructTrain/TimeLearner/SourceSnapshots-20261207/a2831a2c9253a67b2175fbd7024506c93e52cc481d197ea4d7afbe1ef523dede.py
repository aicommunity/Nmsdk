from pathlib import Path
import json,sys,os,hashlib,time
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-audited-response-timing-win-ar3'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve,_configured_root
record=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',object='objects/sha256/31/31e791bdbe3a6eb628c16b06806cb63a45a9b6f8fe7f7bbab2edebcf91cf4b6d',sha256='31e791bdbe3a6eb628c16b06806cb63a45a9b6f8fe7f7bbab2edebcf91cf4b6d',bytes=455524)
r=dict(configured_root=repr(_configured_root(None)),explicit_root='//10.245.1.17/Nmsdk-StructTrainExpArchive');start=time.monotonic()
try:
 p=resolve(record,root=r['explicit_root']);r['readable']=True;r['bytes']=p.stat().st_size;r['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
except Exception as e:r.update(readable=False,reason=str(e),exception=type(e).__name__)
r['seconds']=time.monotonic()-start;r['configured_root_initial_codepoints']=[ord(c)for c in str(_configured_root(None))[:8]];print(json.dumps(r))
