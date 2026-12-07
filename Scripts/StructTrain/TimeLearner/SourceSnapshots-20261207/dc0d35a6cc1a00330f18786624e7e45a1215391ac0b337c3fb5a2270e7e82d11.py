from tl_remote_api_20261130 import *
import concurrent.futures
s8=r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');j='branchpsi10-m40-win8-recognition-20261130';C=B/'controls'/j;r=dict(phases={p:(B/'jobs'/(j+'-'+p)).is_dir()for p in ['conversion','baseline','threshold','confirmation','frozen-test']},source_folder=(B/'jobs'/(j+'-source')).is_dir(),control_files=[p.name for p in C.iterdir()if p.is_file()]);print(json.dumps(r))
'''
s4=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Jump12-ClassicRsGen-archived-Train-native-audit4-20261130';r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','owner.json','failure.json']if(O/n).is_file()};r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-Jump12-ClassicRsGen-archived-Train-native-audit4-20261130.service','-p','MainPID','-p','ActiveState','-p','InvocationID','-p','ControlGroup'],text=True);print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'win8-BranchRsPSI10-archive-readiness','8',s8,py='C:/Python313/python.exe'):'Win8',e.submit(remote,'worker4-original-archive-audit-now','4',s4):'Worker4'}
 for f in concurrent.futures.as_completed(fs):print(fs[f],json.dumps(f.result())[:4000])
