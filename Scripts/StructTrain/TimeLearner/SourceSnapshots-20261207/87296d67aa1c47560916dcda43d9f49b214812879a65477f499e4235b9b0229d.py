from pathlib import Path
import json,collections
root=Path('C:/Projects/TimeLearnerWorker/jobs/windows-elder-fixed-threshold8-a1/native')
o=json.loads((root/'trial-0.json').read_bytes())
print(json.dumps({'keys':list(o),'small_fields':{k:v for k,v in o.items() if k!='samples'},
    'history_lengths':dict(collections.Counter(len(s['stimulus_history']) for s in o['samples'])),
    'nonempty_history_prefix':[{'time':s['time'],'stimulus':s['stimulus'],'history':s['stimulus_history']} for s in o['samples'] if s['stimulus_history']][:10],
    'stimulus_rising_edges':[s['time'] for i,s in enumerate(o['samples']) if s['stimulus']>0 and (i==0 or o['samples'][i-1]['stimulus']<=0)]}))
