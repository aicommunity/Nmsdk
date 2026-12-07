from pathlib import Path
import os,sys,json,base64,hashlib
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
short=json.loads((R/'Docs/StructTrain/TimeLearner/BranchRsBalancedShort16Complete-20261201.json').read_bytes());row=next(r for r in short['cases']if r['case_id']=='preserve-0');foil=next(t for t in row['trials']if t['label']=='foil'and t['native_spike_times']);fp_index=foil['presentation_index']
s=r'''from pathlib import Path
import json,base64,hashlib
C=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/M40-BranchRs-balanced-short16-independent-gallery-20261202-r2');selected=[]
for group,prefix,full in [('soma-figures','preserve-6-3',True),('LT-figures','preserve-6-3',False),('soma-figures','preserve-0-'+str(FP_INDEX),True),('LT-figures','preserve-0-'+str(FP_INDEX),False)]:
 files=sorted(p for p in(C/group).glob(prefix+'*.png')if('positive-full'in p.name)if full)if full else sorted(p for p in(C/group).glob(prefix+'*.png')if p.name==prefix+'.png')
 if len(files)!=1:raise ValueError('selected_figure_not_unique:'+group+':'+prefix+':'+str([p.name for p in files]))
 p=files[0];raw=p.read_bytes();selected.append(dict(group=group,name=p.name,source=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode()))
print(json.dumps(dict(files=selected,new_Native_calls=0)))
'''.replace('FP_INDEX',str(fp_index))
v=remote('balanced16-selected-figures-20261202','17',s,timeout=60);out=T/'TimeLearner-Balanced16-selected-QA-20261202';out.mkdir(exist_ok=True);records=[]
for r in v['files']:
 raw=base64.b64decode(r.pop('base64'),validate=True);assert len(raw)==r['size']and hashlib.sha256(raw).hexdigest()==r['sha256'];p=out/(r['group']+'-'+r['name']);assert not p.exists();p.write_bytes(raw);records.append(dict(**r,local=str(p)))
(out/'sources.json').write_text(json.dumps(dict(files=records,foil_trial=foil,new_Native_calls=0),ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(dict(files=[r['local']for r in records],foil_trial=foil),ensure_ascii=False))
