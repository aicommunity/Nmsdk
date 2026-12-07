from tl_remote_api_20261130 import *
import concurrent.futures
specs=[('4','python3','/home/user/Nmsdk-experiments/readbacks/M40-three-GenNs-search-policies-independent-replay4-20261130'),('12','python3','/home/user/Nmsdk-experiments/readbacks/Jump12-Pulse0d-SDK-and-actual-loaded-runtime-primary-20261130'),('8','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker/controls/classic-nsgen-roundrobin1-win8-primary-20261130'),('17','python3','/media/user/Data/TimeLearnerRefactor/readbacks/Gen-Ns-fixed-Branch-geometry-upper-counts-M40-20261130'),('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker/controls/classic-nsgen-cap8-win14-actual-test-20261130')]
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as e:
 fs={e.submit(remote,'latest-work-'+ip,ip,"from pathlib import Path\nimport json\nO=Path("+repr(p)+")\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in ['controller-terminal.json','terminal.json','failure.json']if(O/n).exists()}))\n",py=py):ip for ip,py,p in specs}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:4800])
