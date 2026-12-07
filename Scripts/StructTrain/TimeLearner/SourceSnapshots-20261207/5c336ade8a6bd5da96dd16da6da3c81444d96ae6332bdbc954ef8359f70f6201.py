from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');job='m40-core12-generation2-cache-publication-20261203';O=B/'readbacks'/job;r={}
for f in ['terminal.json','failure.json','owner.json']:
 p=O/f
 if p.exists():r[f]=json.loads(p.read_bytes())
r['published_case_receipts']=[p.name for p in O.glob('*.json')];r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','LoadState','-p','ActiveState','-p','InvocationID'],text=True)
if 'owner.json'in r:
 owner=r['owner.json'];proc=Path('/proc')/str(owner['pid']);r['original_identity_live']=proc.exists()and(proc/'stat').read_text().rsplit(') ',1)[1].split()[19]==owner['start_ticks']
print(json.dumps(r))
'''
r=remote('core12-generation2-cache-publication-current-20261203','17',s,timeout=45);(T/'tl-core12-generation2-cache-publication-current-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps({k:v for k,v in r.items()if k!='terminal.json'}));
if 'terminal.json'in r:
 t=r['terminal.json'];print(json.dumps({'execution':t['execution'],'models':t['models'],'logical_figure_sets':t['logical_figure_sets'],'cases':[{'case_id':c['case_id'],'destination':c['destination'],'cache_manifest_object':c['cache_manifest_object'],'receipt_keys':list(c['cache_manifest'])}for c in t['cases']]}))
