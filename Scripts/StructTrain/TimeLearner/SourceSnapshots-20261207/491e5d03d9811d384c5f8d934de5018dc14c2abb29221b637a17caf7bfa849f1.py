from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');J='Jump12-Data2-archive-reference-proof-20261201';O=B/'readbacks'/J;sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'));from Scripts.StructTrain.TimeLearner.runtime import file_record
files={}
for p in [O/'failure.json',O/'terminal.json',O/'new_data2-tests.json',O/'legacy_primary-tests.json',O/'actual-Data2-roundtrip.json']:
 if p.is_file():files[p.name]=dict(record=file_record(p),value=json.loads(p.read_bytes()))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True),files=files)))
'''
v=remote('Jump12-Data2-archive-proof-results-20261201','12',s,timeout=60)
print(v['state'])
for name,r in v['files'].items():
 v=r['value'];print(name,json.dumps({k:v.get(k)for k in ['reason','execution','testsRun','expected_tests','failures','errors','skipped','new_Native_calls','real_CIFS_hardlink_and_full_hash_readback','standalone_data_root_without_primary_root']},ensure_ascii=False))
 if name=='failure.json':print(v['traceback'][-4000:])
