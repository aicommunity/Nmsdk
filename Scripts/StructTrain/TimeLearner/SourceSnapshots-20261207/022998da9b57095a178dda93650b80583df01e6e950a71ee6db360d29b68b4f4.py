from pathlib import Path
import sys,os,json,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
p=R/'Docs/StructTrain/TimeLearner/RetainedFast3GalleryDeclaration-20261203.json';d=json.loads(p.read_bytes());active=[r for r in d['cases'] if r['state']=='dispatched'];assert len(active)<=1
if active:
 row=active[0];q=row['request']
 s=r'''from pathlib import Path
import json,subprocess,sys
q=PAYLOAD;B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
r={}
for f in ['terminal.json','failure.json','owner.json']:
 p=O/f
 if p.exists():r[f]=json.loads(p.read_bytes())
r['unit']=subprocess.check_output(['systemctl','--user','show',q['unit'],'-p','MainPID','-p','LoadState','-p','ActiveState','-p','InvocationID'],text=True)
if 'owner.json'in r:
 owner=r['owner.json'];proc=Path('/proc')/str(owner['pid']);r['original_identity_live']=proc.exists()and(proc/'stat').read_text().rsplit(') ',1)[1].split()[19]==owner['start_ticks']and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==owner['boot_id']
r['reserved']=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect()['reserved']
print(json.dumps(r))
'''.replace('PAYLOAD',repr(q))
 state=remote('fast3-gallery-advance-'+row['case_id'].lower(),'17',s,timeout=45);row['actual_readback']=state
 if state.get('original_identity_live') is True:
  p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'running':row['case_id'],'owner':state.get('owner.json')}));raise SystemExit(0)
 assert state.get('original_identity_live')is False and state['reserved']['slots']==0,repr(state)
 if 'failure.json'in state:row['state']='failed';p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8');raise RuntimeError(state['failure.json']['reason'])
 assert state['terminal.json']['execution']=='completed' and state['terminal.json']['observations']==q['expected_observations']
 row['state']='rendered_awaiting_cache_publication'
if '--record-only' in sys.argv:
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'rendered':sum(r.get('actual_readback',{}).get('terminal.json',{}).get('execution')=='completed'for r in d['cases'])}));raise SystemExit(0)
priority=[r['case_id']for r in d['cases'] if r['case_id'].endswith('-recognition')]+[r['case_id']for r in d['cases']if r['case_id'].endswith('-baseline')]
if '--case' in sys.argv:
 desired=sys.argv[sys.argv.index('--case')+1];assert desired in priority;priority=[desired]+[x for x in priority if x!=desired]
remaining=[next(r for r in d['cases']if r['case_id']==name)for name in priority if next(r for r in d['cases']if r['case_id']==name)['state']=='declared_not_started']
if not remaining:
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'all_rendered':True,'models':len(d['cases'])}));raise SystemExit(0)
row=remaining[0];q=row['request'];D=T/(q['job_id']+'-controls');assert not D.exists();D.mkdir()
import subprocess,hashlib
for name,key,path in [('worker.py','worker_sha256','Scripts/StructTrain/TimeLearner/linux_prepared_gallery_renderer.py'),('renderer.py','renderer_sha256','Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py')]:
 raw=subprocess.check_output(['git','-C',str(R),'show',q['source_commit']+':'+path]);assert hashlib.sha256(raw).hexdigest()==q[key];ast.parse(raw);(D/name).write_bytes(raw)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');row['state']='preparing_dispatch';p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
launch=control_dispatch('17',q['base'],q['job_id'],D,memory=q['memory_bytes'],wall=q['maximum_wall_seconds'],transport_timeout=55,cpu_quota_percent=200);row.update(state='dispatched',dispatch=launch);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'launched':row['case_id'],'dispatch':launch,'rendered':sum(r.get('actual_readback',{}).get('terminal.json',{}).get('execution')=='completed'for r in d['cases'])}))
