from pathlib import Path
import sys,os,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
ref=json.loads((T/'tl-core12-Win14-reader-current-20261203.json').read_bytes())['terminal']['reader']
s=r'''
from pathlib import Path
import json,base64,hashlib
r=REF;p=Path(r['path']);b=p.read_bytes();assert len(b)==r['size']and hashlib.sha256(b).hexdigest()==r['sha256'];print(json.dumps({'record':r,'base64':base64.b64encode(b).decode()}))
'''.replace('REF',repr(ref))
r=remote('core12-Win14-independent-reader-bytes-20261203','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=50);b=base64.b64decode(r['base64'],validate=True);assert hashlib.sha256(b).hexdigest()==ref['sha256'];(T/'tl-core12-independent-reader-actual-20261203.json').write_bytes(b);d=json.loads(b)
print(json.dumps({'phases':len(d['cases']),'observations':d['complete_observations'],'all_counts_match':d['all_original_counts_match'],'timing_keys':list(d['cases'][0]['timing']),'first_timing':str(d['cases'][0]['timing'])[:1800]}))
