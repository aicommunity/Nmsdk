from pathlib import Path
import sys,json,datetime,traceback
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-DATA-tools-only-bb31'));sys.dont_write_bytecode=True
r={'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'requested_share':'//10.245.1.12/Nmsdk-StructTrainExpArchive'}
try:
 from Scripts.StructTrain.TimeLearner.external_archive import _root
 a=_root(Path(r['requested_share']));r['archive_identity_verified']=True;r['archive_marker']=json.loads((a/'archive.root.json').read_bytes());r['resolved_root']=str(a)
except BaseException as e:r['archive_identity_verified']=False;r['error']={'reason':str(e),'type':type(e).__name__}
print(json.dumps(r))
