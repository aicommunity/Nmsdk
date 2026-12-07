from pathlib import Path
import importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=importlib.util.find_spec('matplotlib');out={'matplotlib':None if s is None else {'origin':s.origin,'search_locations':list(s.submodule_search_locations or [])}}
for name in ('windows-count-stopped-baseline-a1','windows-count-stopped-threshold-a1'):
 a=json.loads((b/'controls'/name/'independent-audit.json').read_bytes());m=a['native_evidence']['metrics'];out[name]={'model_revision':m['model_revision'],'effective_threshold':m['effective_threshold']}
c=b/'controls/windows-count-physical-export-replay-queue-a1';out['DATA_queue']={n:json.loads((c/n).read_bytes()) for n in ('state.json','terminal.json','exception.json') if (c/n).exists()}
print(json.dumps(out))
