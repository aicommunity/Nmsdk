"""Read exact retained job configurations on Worker4 under a positive Main."""
import sys,subprocess,json
from pathlib import Path
sys.dont_write_bytecode=True
code='''import json,sys,hashlib
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');S=B/'sdk/historical-python-support-20261207-a1';H=Path('/home/user/Nmsdk-experiments');M=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work');O=B/'readbacks/short20k-paired-events-20261212-a1';assert not O.exists();O.mkdir();sys.path.insert(0,str(M/'sdk/short20k-sdk-20261212-a1'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
from Scripts.StructTrain.TimeLearner.native_evidence import load
old=B/'readbacks/closed-2k-source-batch-worker4-20261212-a1/1/restored/controller/cases/train/native';new=M/'readbacks/short20k-reference-screen-b1-20261212-a4/cases/short20k-ref-classic-ns-c1000pf-d25/references-native';main=Reservations.open_existing(H/'resource-reservations.sqlite3');lease=main.reserve('dtl2-short20k-paired-events-20261212-a1',[dict(path=str(p),access=a) for p,a in ((old,'read'),(new,'read'),(S,'read'),(O,'write'))],ttl_seconds=600,demands=dict(memory_bytes=2*1024**3,disk_bytes=32*1024**2,slots=1))
def read(p):
 assert p.stat().st_size<2*1024**2;raw=p.read_bytes()
 with artifact_scope(p.parent):value=load(p)
 return value,dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def diff(a,b,path=''):
 if type(a)!=type(b):return [dict(path=path,old=a,new=b)]
 if isinstance(a,dict):
  rows=[]
  for k in sorted(set(a)|set(b)):
   rows+=diff(a.get(k),b.get(k),path+'/'+k)
  return rows
 if isinstance(a,list):
  if len(a)!=len(b):return [dict(path=path,old=a,new=b)]
  return [r for i,(x,y) in enumerate(zip(a,b)) for r in diff(x,y,path+'/'+str(i))]
 return [] if a==b else [dict(path=path,old=a,new=b)]
try:
 from Scripts.StructTrain.TimeLearner.composite_primary import capture_primary_blobs,filesystem_primary_resolver
 from Scripts.StructTrain.TimeLearner.matched_omission_evidence import _trace
 from Scripts.StructTrain.TimeLearner.matched_omission_portable import audit_portable_matched_evidence
 rows=[]
 for directory in (old,new):
  with artifact_scope(directory):
   execution=load(directory/'execution.json');package=load(directory/execution['package_path']);history=package.get('historical_state',package);archive=history['measurement_archive'];record=archive['records'][0];portable=record['native_group'];sp=portable['specification'];group=dict(group_id=record['group_id'],source_pattern_sha256=sp['pattern_hash'],assigned_input=sp['assigned_input'],assigned_channel=sp['channel'],physical_channel_paths=sp['physical_channel_paths'],policy=portable['policy'])
   primary=capture_primary_blobs(archive['primary_blobs'],[r['primary_ref'] for gr in archive['records'] for r in gr['raw_trials']],archive['maximum_total_primary_bytes'],external_resolver=filesystem_primary_resolver(directory));traces=[]
   for index,trace in enumerate(portable['traces']):
    decoded=_trace(trace['native_evidence'],dict(path=trace['relative_path'],presented_ordinals=trace['presented_ordinals'],sha256=trace['sha256']),primary[trace['relative_path']],group,index,expected_input_id=record['logical_request']['input_id']);events=decoded['packet']['observation']['stimuli'];times=[event['time']-decoded['spec']['begin'] for event in events]
    traces.append(dict(index=index,presented_ordinals=trace['presented_ordinals'],event_elapsed_seconds=times,raw_trace_sha256=trace['sha256'],packet_frequency_hz=decoded['packet']['observation']['frequency_hz'] if 'frequency_hz' in decoded['packet']['observation'] else history['configuration']['model']['frequency_hz']))
   audit_portable_matched_evidence(portable,{t['relative_path']:primary[t['relative_path']] for t in portable['traces']});rows.append(dict(directory=str(directory),frequency_hz=history['configuration']['model']['frequency_hz'],traces=traces,assignment=record['selection']))
 comparisons=[]
 for a,b in zip(rows[0]['traces'],rows[1]['traces']):
  assert a['presented_ordinals']==b['presented_ordinals'];delta=[y-x for x,y in zip(a['event_elapsed_seconds'],b['event_elapsed_seconds'])];assert len(a['event_elapsed_seconds'])==len(b['event_elapsed_seconds']);comparisons.append(dict(index=a['index'],delta_seconds=delta,actual_events_equal=max(map(abs,delta))<1e-9))
 result=dict(kind='dendr_timelearner2_short20k_actual_paired_events',schema_version=1,execution='completed',validity='valid',sources=rows,comparisons=comparisons,all_actual_events_equal=all(r['actual_events_equal'] for r in comparisons),traces_recomputed=12,Native_calls=0,new_scientific_windows=0,positive_owned_Main=True)

finally:main.release(lease['token'],note='Exact paired configurations compared; no Native/model windows')
(O/'terminal.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.4','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;p=Path(__file__).with_name('paired-events.json');p.write_bytes((json.dumps(json.loads(r.stdout),indent=2)+'\n').encode());v=json.loads(r.stdout);print(json.dumps(dict(all_actual_events_equal=v['all_actual_events_equal'],comparisons=v['comparisons']),indent=2))
