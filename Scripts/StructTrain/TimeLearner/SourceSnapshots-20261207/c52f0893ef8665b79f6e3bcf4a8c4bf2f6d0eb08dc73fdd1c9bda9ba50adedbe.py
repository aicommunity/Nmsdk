from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json
R=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-Console0d-runtime-portability4-20261130-r2/restored');print(json.dumps(dict(ini=(R/'native-runtime/NeuroModelerConsole.ini').read_text(),libraries=json.loads((R/'runtime-manifest.json').read_bytes())['resolved_libraries'])))
'''
s11=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');j='Elder-quota-six-receipt-and-actual-DATA-recovery-20261130';O=B/'readbacks'/j;r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json','owner.json']if(O/n).is_file()};r['OS']=Path('/etc/os-release').read_text();r['tools']={x:subprocess.run(['which',x],capture_output=True,text=True).stdout.strip()for x in ['readelf','ldd','python3','git']};print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'portable-runtime-original-ini','4',s4):'runtime',e.submit(remote,'Elder-DATA-recovery-and-runtime-tools','11',s11):'Elder'}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:5500])
