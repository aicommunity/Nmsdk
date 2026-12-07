from tl_remote_api_20261130 import *
import concurrent.futures
s11="""from pathlib import Path
import json
O=Path('/home/user/timelearner-refactor/readbacks/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r2');print(json.dumps(dict(files=[p.name for p in O.iterdir()]if O.exists()else [],records={n:json.loads((O/n).read_bytes())for n in ['failure.json','terminal.json','candidate-Classic-Rs-baseline-result.json']if(O/n).is_file()})))
"""
s4="""from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/M40-BranchNsPSI10-independent-Soma-LT-gallery4-20261130';N=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-classic-m40-20261130/train/native');print(json.dumps(dict(gallery={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()},native_files=[p.relative_to(N).as_posix()for p in N.iterdir()][:35],artifact_paths=[v['path']for v in json.loads((N/'execution.json').read_bytes())['artifacts']][:35])))
"""
s8="""from pathlib import Path
import json
O=Path('D:/Projects/TimeLearnerWorker/controls/M40-six-Ns-original-Train-primary-Win8-archive-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['failure.json','terminal.json','owner.json']if(O/n).is_file()}))
"""
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
 fs={e.submit(remote,'Elder-real-pair-r2-current','11',s11):'Elder',e.submit(remote,'Worker4-gallery12-and-primary-schema','4',s4):'4',e.submit(remote,'Win8-six-Ns-archive-current','8',s8,py='C:/Python313/python.exe'):'8'}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:4000])
