from pathlib import Path
import base64,json,sys,hashlib
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();out=b/'jobs/windows-large-branch-data3-eight-di34';queue=b/'controls/windows-large-Branch-frozen-eight-di34';r=json.loads((out/'terminal.json').read_bytes());assert r['execution']=='completed'and r['validity']=='valid'and r['complete_observations']==8
assert not live(api,k,json.loads((queue/'queue-owner.json').read_bytes()))and all(not live(api,k,json.loads(p.read_bytes()))for p in out.rglob('owned-process.json'))
c=b/'controls/windows-large-Branch-eight-comparison-primary-di47';assert not c.exists();c.mkdir();files={}
for prefix,root in [('evaluation',out),('inputs',b/'jobs/windows-large-branch-data3-eight-di34-inputs'),('controls',b/'controls/windows-large-branch-data3-eight-di34'),('declaration',queue)]:
 for p in root.rglob('*'):
  assert not p.is_symlink()and not p.is_junction()
  if p.is_file():files[prefix+'/'+p.relative_to(root).as_posix()]=p
bundle=create_native_bundle(files,c/'package',dictionary_bytes=32*1024**2,deduplicate_content=True);p=c/'package/primary.tar.xz';assert p.stat().st_size<8*1024**2
record=dict(kind='timelearner_Windows_completed_DATA3_eight_primary_transfer',schema_version=1,primary=file_record(p),bundle=bundle,bundle_file=file_record(c/'package/bundle.json'),archive_base64=base64.b64encode(p.read_bytes()).decode(),source_terminal=r,all_native_source_owners_closed=True,scientific_verdict=None)
(c/'transfer-identity.json').write_bytes((json.dumps({k:v for k,v in record.items()if k not in ('archive_base64','bundle')},indent=2)+'\n').encode());print(json.dumps(record))