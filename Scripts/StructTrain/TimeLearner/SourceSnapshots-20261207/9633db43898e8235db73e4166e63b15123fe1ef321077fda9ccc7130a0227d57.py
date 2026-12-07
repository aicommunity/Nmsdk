from pathlib import Path
import base64,hashlib,json,os,sys
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
host=sys.argv[1]
metadata=json.loads((T/('tl-CNs-'+('Classic'if host=='12'else'Branch')+'-figure-metadata-20261205.json')).read_bytes())
fm=metadata['figure-manifest-'+host+'.json'];lt=metadata['LT-report-'+host+'.json']
layout=next(x for x in json.loads((T/'tl-CNs-archive-layout-20261205.json').read_bytes())if x['name']=='COn-closed-figure-publication-'+host+'-20261130.json')['manifest']['members']
figs={f['response']:next(x for x in fm['figures']if x['response']==f['response'])for f in fm['figures']}
target=figs['TP'];fp=figs['FP'];tn=figs['TN'];items=[]
def add(role,member,trial_id):
 r=layout[member];items.append(dict(role=role,member=member,trial_id=trial_id,bytes=r['bytes'],sha256=r['sha256']))
add('Soma_target_full','report/figures/'+next(x['name']for x in target['files']if x['name'].endswith('.png')),target['trial_id'])
for role,f,view in [('LT_target_full',target,'overview'),('LT_target_positive_peak_detail',target,'positive-lobe-detail-measured-peak'),('LT_false_positive_positive_full',fp,'positive-lobe-detail-overview'),('LT_true_negative_positive_full',tn,'positive-lobe-detail-overview')]:
 trial=next(t for t in lt['trials']if t['trial_id']==f['trial_id'])
 v=next(x for x in trial['views']if x['view']==view or (view.endswith('measured-peak')and x['view'].startswith(view)))
 add(role,'report/LT/'+trial['folder']+'/'+next(x for x in v['files']if x.endswith('.png')),trial['trial_id'])
script='''from pathlib import Path
import base64,hashlib,json
q=PAYLOAD;root=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-CNs-On-original-pair-independent-20261205-r3/figures-restored-'+q['host']);out=[]
for r in q['items']:
 p=root/r['member'];b=p.read_bytes();assert len(b)==r['bytes']and hashlib.sha256(b).hexdigest()==r['sha256'];out.append(dict(record=r,original_path=str(p),base64=base64.b64encode(b).decode()))
print(json.dumps(out))
'''.replace('PAYLOAD',repr(dict(host=host,items=items)))
q=remote('CNs-selected-original-PNG5-'+host+'-20261205','4',script,timeout=55)
dest=T/'tl-CNs-selected-original-PNG10-20261205';dest.mkdir(exist_ok=True);records=[]
for v in q:
 r=v['record'];b=base64.b64decode(v['base64'],validate=True);assert hashlib.sha256(b).hexdigest()==r['sha256']and len(b)==r['bytes'];p=dest/(host+'-'+r['role']+'.png')
 if p.exists():assert p.read_bytes()==b
 else:p.write_bytes(b)
 records.append(dict(**r,local_path=str(p),original_path=v['original_path']))
(T/('tl-CNs-selected-original-PNG5-'+host+'-20261205.json')).write_text(json.dumps(dict(host=host,records=records,original_byte_identities_verified=True,actually_viewed=False),indent=2),'utf8')
for r in records:print(r['local_path'])
