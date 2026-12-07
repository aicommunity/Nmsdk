from tl_remote_api_20261130 import *
import concurrent.futures
s17=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130';print(json.dumps(dict(records={n:json.loads((O/n).read_bytes())for n in ['owner.json','terminal.json','failure.json','classic-source-control-comparison.json']if(O/n).is_file()},completed=[p.name for p in O.glob('*-result.json')])) )
'''
s12=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-same-runtime-Classic-Ns-pair-native-conversion-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(O/n).is_file()}))
'''
s14=r'''from pathlib import Path
import json
O=Path('C:/Projects/TimeLearnerWorker/controls/classic-nsgen-cap32-win14-primary-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','owner.json']if(O/n).is_file()}))
'''
s4=r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');print(json.dumps(dict(recovery16_tasks=[p.name for p in(B/'readbacks').iterdir()if'Recovery16'in p.name or'recovery16'in p.name],latest_classic_catalogue=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive/experiments/2026-11-30/Win14-ClassicNs-Gen-cap32-actual-frozen-Test-20261130.json').is_file())))
'''
jobs={'M40-Ns-mechanism':('17','python3',s17),'Jump12-pair-conversion':('12','python3',s12),'Win14-Classic32-archive':('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',s14),'Worker4-next-figure-admission':('4','python3',s4)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as e:
 fs={e.submit(remote,'next-cycle-'+k,*[v[0],v[2]],py=v[1]):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:2500])
