from tl_remote_api_20261130 import *
import concurrent.futures
s11="""from pathlib import Path
import json
B=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-quota-six-receipt-and-actual-DATA-recovery-20261130-r2');r=json.loads((B/'receipt.json').read_bytes());print(json.dumps(dict(keys=list(r),first=r.get('cases',[None])[0],files=[dict(name=p.name,size=p.stat().st_size)for p in B.iterdir()if p.name.endswith('DATA.json')])))
"""
s4="""from pathlib import Path
import json
p=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-branch-m40-20261130/train/native/train_stopped_summary.json');s=json.loads(p.read_bytes());h=s['historical_summary'];print(json.dumps(dict(keys=list(h),rejections=h.get('rejections',[])[:2],recoveries=h.get('recovery_ledger',[])[:2],summary_keys=list(s))))
"""
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Elder-DATA-receipt-schema','11',s11):'Elder',e.submit(remote,'Worker4-rejections-schema','4',s4):'4'}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:9500])
