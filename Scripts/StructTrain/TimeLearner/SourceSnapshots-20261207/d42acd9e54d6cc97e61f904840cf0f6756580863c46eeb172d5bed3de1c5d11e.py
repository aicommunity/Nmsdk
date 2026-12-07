import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,subprocess
from pathlib import Path
B=Path('/home/user/Nmsdk-experiments');j='Jump12-matched-ClassicRs-legacy-frozen8-20261204-r1';O=B/'readbacks'/j
r=dict(parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','final-closure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
p=Path('/home/user/TimeLearnerCadenceOutputs/Jump12-matched-ClassicRs-legacy-native-Train-20261204-r4/ClassicRsLegacy/native/matched-training/Classic-Rs/legacy/events.json');events=json.loads(p.read_bytes())['events'];out=[];last=None
for row in events:
 if row['lengths']!=last:out.append({k:row[k] for k in ['model_time','lengths','synapses']});last=row['lengths']
 if len(out)==6:break
r['initial_growth_events']=out
print(json.dumps(r))
'''
r=remote('ClassicRs-legacy-Test-check-20261204','12',s,timeout=45);(T/'tl-ClassicRs-legacy-Test-check-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
out={'parent':r['parent'],'initial_growth_events':r['initial_growth_events']}
for n in ['failure.json','final-closure.json']:
 if n in r:out[n]=r[n] if n.startswith('failure') else r[n]['all_processes_closed']
if 'terminal.json' in r:
 t=r['terminal.json'];out['terminal']={k:t[k] for k in ['execution','validity','threshold','threshold_really_confirmed']};out['phases']={k:dict(counts=v['metrics']['pooled_counts'],lags=v['target_spike_lags_from_last_input']) for k,v in t['phases'].items()}
print(json.dumps(out))
