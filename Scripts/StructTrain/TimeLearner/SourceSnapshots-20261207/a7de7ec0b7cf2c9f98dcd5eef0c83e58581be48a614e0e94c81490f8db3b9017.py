from pathlib import Path
import json,subprocess,hashlib
B=Path('/media/user/Data/TimeLearnerRefactor');job='m40-classicns-short16-cache-publication-20261203';O=B/'readbacks'/job;r={}
for n in ['failure.json','terminal.json','owner.json','source-administrative-closeout.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
if 'terminal.json'in r:
 t=r['terminal.json'];P=Path(t['destination']);raw=(P/'cache.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==t['cache_manifest_object']['sha256'];d=json.loads(raw);r['cache_summary']={k:d[k]for k in ['expanded_bytes','indexes','full_destination_read_passes','all_local_file_links_resolve','visual_QA_complete']};r['cache_summary']['files']=len(d['files']);r['selected_QA_bound_to_published_bytes']={}
 for ch,ident in [(ch,i)for ch in ['soma-figures','LT-figures']for i in ['preserve-0-0','preserve-1-2','preserve-0-1','preserve-0-3']]:
  name=ch+'/'+ident+'-positive-full.png';p=P/name;b=p.read_bytes();actual=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest());assert actual==d['files'][name];r['selected_QA_bound_to_published_bytes'][name]=actual
print(json.dumps(r))
