import json,sys,io,unittest,os,tarfile,hashlib
from pathlib import Path
source,output=sys.argv[1:];sys.path.insert(0,source);out=Path(output).parent;control=Path(__file__).parent
archive=control/'fixtures.tar.xz';assert hashlib.sha256(archive.read_bytes()).hexdigest()=='b89fe9d334f73dd92d29ac5d9670308965d7aad5e4957fda3a1f7d90213f0cb5'
manifest=json.loads((control/'fixtures-manifest.json').read_bytes());records={r['path']:r for r in manifest['records']};fixtures=out/'fixtures';fixtures.mkdir();source_records=[]
with tarfile.open(archive,'r:xz') as tar:
 for model in ['Classic','Branch']:
  for norm in ['N0','N1']:
   relative='runs/pipeline-'+model+'-'+norm+'/input/job.json';name='s09-native-preflight-normal-a4/corpus/'+relative;raw=tar.extractfile(name).read();expected=records[name];assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'];p=fixtures/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);source_records.append(dict(path=relative,bytes=len(raw),sha256=expected['sha256']))
os.environ['TIMELEARNER_NATIVE_PREFLIGHT_DIR']=str(fixtures)
from Scripts.StructTrain.TimeLearner.recording_validation import MODULES
names=['Scripts.StructTrain.TimeLearner.tests.'+n for n in MODULES]+['Scripts.StructTrain.TimeLearner.tests.test_prepare_native_matrix'];suite=unittest.defaultTestLoader.loadTestsFromNames(names)
def ids(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):yield from ids(t)
  else:yield t.id()
identities=list(ids(suite));log=io.StringIO();r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);Path(output).with_suffix('.log').write_text(log.getvalue(),encoding='utf-8')
q=dict(kind='recording_open_handle_identity_validation',schema_version=1,testsRun=r.testsRun,test_ids=identities,failures=[(t.id(),v) for t,v in r.failures],errors=[(t.id(),v) for t,v in r.errors],skipped=[(t.id(),v) for t,v in r.skipped],fixture_archive_sha256='b89fe9d334f73dd92d29ac5d9670308965d7aad5e4957fda3a1f7d90213f0cb5',cold_templates=source_records,native_neural_calculation=False,full_R1_R4_acceptance=False,scientific_verdict=None)
Path(output).write_text(json.dumps(q,indent=2)+'\n',encoding='utf-8');assert r.testsRun==170 and not r.failures and not r.errors and not r.skipped
