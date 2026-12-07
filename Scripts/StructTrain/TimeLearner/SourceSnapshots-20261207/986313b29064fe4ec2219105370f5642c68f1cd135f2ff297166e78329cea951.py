from tl_remote_api_20261130 import *
import concurrent.futures
specs=[('8','C:/Python313/python.exe','D:/Projects/TimeLearnerWorker/controls/classic-nsgen-roundrobin1-win8-actual-test-20261130'),('12','python3','/home/user/Nmsdk-experiments/readbacks/jump12-gen-ns-pair-test-20261130'),('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe','C:/Projects/TimeLearnerWorker/controls/classic-gen-ns32-pulse-dependence14-20261130'),('4','python3','/home/user/Nmsdk-experiments/readbacks/Gen-Ns-fixed-geometry-eight-probes-analysis4-20261130-r3')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as e:
 fs={e.submit(remote,'new-work-check-'+ip,ip,"from pathlib import Path\nimport json\nO=Path("+repr(path)+")\nprint(json.dumps({n:json.loads((O/n).read_bytes())for n in ['controller-terminal.json','terminal.json','failure.json','repeat-result.json','third-pulse-prepared.json','result.json']if(O/n).exists()}))\n",py=py):ip for ip,py,path in specs}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:11000])
