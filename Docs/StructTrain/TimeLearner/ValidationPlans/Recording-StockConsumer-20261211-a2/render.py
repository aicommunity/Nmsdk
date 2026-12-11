import sys,os,json,hashlib,unittest,io,ctypes
from pathlib import Path
c=Path(__file__).parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);source=Path(q['source']);corpus=Path(q['corpus'])
sys.path.insert(0,str(source))
ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
ctypes.windll.kernel32.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
s=json.loads((corpus/'SHA256SUMS.json').read_bytes())
for n,sha in s.items():assert hashlib.sha256((corpus/n).read_bytes()).hexdigest()==sha,n
m=json.loads((corpus/'manifest.json').read_bytes());bundle=json.loads((corpus/'bundle.json').read_bytes())
assert bundle=={k:m[k] for k in ('members','archive_bytes','archive_sha256')}
restore_native_bundle(corpus/'bundle.json',out/'restored')
os.environ['TIMELEARNER_STOCK_THRESHOLD_STUDY']=str(out/'restored/study')
suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_stock_failure_reports.StockFailureBoundaryTest')
log=io.StringIO();r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
(out/'tests.log').write_text(log.getvalue(),encoding='utf-8')
result=dict(testsRun=r.testsRun,failures=[(str(t),v) for t,v in r.failures],errors=[(str(t),v) for t,v in r.errors],skipped=[(str(t),v) for t,v in r.skipped],source_commit=q['source_commit'],corpus_sha256=m['archive_sha256'],restored_members=len(m['members']),full_R1_R4_acceptance=False,scientific_verdict=None)
(out/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
assert r.testsRun==12 and not r.failures and not r.errors and not r.skipped,result
