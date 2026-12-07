from pathlib import Path
import json,hashlib,os
if os.name=='posix':
 import resource
 resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
if os.name=='nt':b=Path('C:/Projects/TimeLearnerWorker');manifest_path=b/'jobs/windows-json-carrier-a1/tmp/compact-native-source/manifest.json';family='windows'
else:
 b=Path('/media/user/Data/TimeLearnerRefactor') if Path('/media/user/Data/TimeLearnerRefactor/source-json-transport-a1').is_dir() else Path('/home/user/timelearner-refactor');family='m40' if b.as_posix().startswith('/media/') else 'elder';manifest_path=b/'readbacks'/('s11-json-carrier-'+family+'-a1')/'worker/tmp/compact-native-source/manifest.json'
m=json.loads(manifest_path.read_bytes());r=m['records'][1]['transport'];p=Path(r['path']);assert p.stat().st_size==r['bytes']<=128*1024**2;raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];v=json.loads(raw);del raw;h=v['historical_summary'];out=dict(worker=family,source_summary=r,model_revision=v['actual_model_revision'],outcome=v['outcome'],reason=v['reason'],parameters=v['parameters'],historical={},terminal={},declared_summary_metadata_only=True,scientific_verdict=None)
for k in ('outcome','reason','actual_parameters','accepted_parameters','tolerances','references','resistance_domains','composite_counters','search_probes','rejections','candidates','recovery_ledger'):
 x=h[k];text=json.dumps(x)
 if len(text)<=18000:out['historical'][k]=x
 elif isinstance(x,list):out['historical'][k]={'count':len(x),'last':x[-2:] if len(json.dumps(x[-2:]))<=18000 else {'last_keys':list(x[-1]) if isinstance(x[-1],dict) else None}}
 elif isinstance(x,dict):out['historical'][k]={'keys':list(x)}
e=v['terminal_event']
for k in ('status','reason','stopped_reason','actual_parameters','search_terminal_parameters','fresh_all_input_verification','wall_seconds','native_transactions','selected'):
 x=e[k]
 if len(json.dumps(x))<=6000:out['terminal'][k]=x
 else:out['terminal'][k]={'keys':list(x)} if isinstance(x,dict) else 'oversized'
domains=h['resistance_domains'];last=domains[-5:];out['historical']={'resistance_domains':[dict((k,x[k]) for k in ('input_index','minimum_resistance','maximum_resistance','status','reason','source_amplitude','controls') if k in x) for x in last]}
out['terminal']={'selected':{k:x for k,x in e['selected'].items() if k not in ('neuron_identity','dataset_identity','capacitance_state')}}
print(json.dumps(out))
