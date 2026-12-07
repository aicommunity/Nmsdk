from pathlib import Path
import sys,json,os
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-operators/jump12-fourth-reader-fq38')
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_native_job import _same_process
b=Path('/home/user/Nmsdk-experiments');out=b/'fourth-readers-metadata-fq69';assert not out.exists();sources={};summary=[]
for label,name,key in [('jump12','jump12-fourth-independent-worker4-fq42','jump12'),('worker4','own-fourth-independent-worker4-fq51','worker4')]:
 r=b/name;terminal=json.loads((r/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['four_changed_native_runs_reaudited'];owner=json.loads((r/'owner.json').read_bytes());assert not _same_process(dict(owner,uid=os.getuid()))
 root=r/'restored'/key;inventory=json.loads((root/'loaded-files-inventory.json').read_bytes())
 for logical,rec in inventory.items():
  actual=file_record(root/logical);assert(actual['sha256'],actual['size'])==(rec['sha256'],rec['size'])
 groups=0
 for p in root.rglob('loaded-files.json'):
  if p.parent.name!='process':continue
  for rec in json.loads(p.read_bytes()):
   logical='actual-loaded-bytes/'+rec['sha256'];assert logical in inventory and inventory[logical]==rec
  groups+=1
 for p in r.iterdir():
  if p.is_file():sources[label+'/'+p.name]=p
 summary.append(dict(reader=label,source=str(r),actual_loaded_members_verified=len(inventory),native_groups_covered=groups,full_primary_members_restored=terminal.get('all602_member_bytes_independently_restored',terminal.get('all671_member_bytes_independently_restored')),analyses=terminal['analyses']))
out.mkdir();(out/'loaded-byte-readback.json').write_text(json.dumps(summary,indent=2)+'\n');sources['loaded-byte-readback.json']=out/'loaded-byte-readback.json';sources['collector.py']=Path(__file__)
packed=create_native_bundle(sources,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);rec=dict(kind='timelearner_completed_fourth_readers_metadata',members=len(packed['members']),objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},all_readers_closed=True,all_actual_native_loaded_bytes_independently_verified=True,scientific_verdict=None);(out/'producer-result.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec))
