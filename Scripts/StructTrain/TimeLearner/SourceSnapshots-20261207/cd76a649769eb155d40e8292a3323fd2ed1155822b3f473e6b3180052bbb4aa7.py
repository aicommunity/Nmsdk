
from pathlib import Path
import sys,json,os,hashlib,tarfile,shutil,time
b=Path('/home/user/timelearner-refactor');out=Path(sys.argv[1]);sys.path.insert(0,str(b/'source-frozen-order-report-batch-a1'));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']='/mnt/nmsdk-structtrain-archive'
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
archive=Path('/mnt/nmsdk-structtrain-archive');original=b/'readbacks/s11-frozen-order-report-batch-elder-a1';j=b/'readbacks/s11-frozen-order-gallery-primary-elder-a1';packed=j/'worker/packed-primary'
def write(name,value):(out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as s:
  for c in iter(lambda:s.read(1024**2),b''):h.update(c)
 return h.hexdigest()
for p in (j,original):assert inspect(p/'process/contained')['all_processes_closed'] and json.loads((p/'worker/terminal.json').read_bytes())['operation_passed']
bundle=json.loads((packed/'bundle.json').read_bytes());primary=store(packed/'primary.tar.xz');bm=store(packed/'bundle.json');assert primary['sha256']==bundle['archive_sha256'] and primary['bytes']==bundle['archive_bytes'];write('archive-stored.json',dict(primary=primary,bundle_manifest=bm))
files={}
for label,root in [('collector',j),('renderer-controls',b/'requests/frozen-order-report-batch-a1/Docs'),('collector-controls',b/'requests/frozen-order-gallery-primary-a1/Docs'),('visual-qa',out)]:
 for current,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=[n for n in dirs if n!='.git' and Path(current)/n!=packed]
  for name in names:
   p=Path(current)/name
   if label=='visual-qa' and name!='visual-qa.json':continue
   if p.is_file() and not p.is_symlink():files[label+'/'+p.relative_to(root).as_posix()]=p
inventory={k:dict(bytes=p.stat().st_size,sha256=sha(p)) for k,p in files.items()};proofpath=out/'provenance.tar.gz'
with tarfile.open(proofpath,'x:gz') as t:
 for k,p in sorted(files.items()):t.add(p,arcname=k,recursive=False)
with tarfile.open(proofpath,'r:gz') as t:
 assert sorted(t.getnames())==sorted(inventory)
 for m in t:
  h=hashlib.sha256();count=0;s=t.extractfile(m)
  for c in iter(lambda:s.read(1024**2),b''):h.update(c);count+=len(c)
  assert dict(bytes=count,sha256=h.hexdigest())==inventory[m.name]
proof=store(proofpath);resolve(proof);qa=json.loads((out/'visual-qa.json').read_bytes());qa_ref=store(out/'visual-qa.json')
source=original/'worker/tmp/frozen-order-all-patterns-gallery';d=archive/'report-cache/2026-11-17/frozen-order-64-elder-a1';tmp=d.with_name(d.name+'.building');assert not d.exists() and not tmp.exists();tmp.mkdir(parents=True)
records=json.loads((j/'worker/primary-bundle-manifest.json').read_bytes())['roots'][0]['files'];copied=0;total=0;prefix='worker/tmp/frozen-order-all-patterns-gallery/'
for key,record in sorted(records.items()):
 if not key.startswith(prefix):continue
 rel=key[len(prefix):];src=source/rel;dst=tmp/rel;assert src.is_file() and not src.is_symlink();assert src.stat().st_size==record['bytes'] and sha(src)==record['sha256'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);assert dst.stat().st_size==record['bytes'] and sha(dst)==record['sha256'];copied+=1;total+=record['bytes']
 if copied%500==0:write('cache-progress.json',dict(copied=copied,bytes=total))
assert copied==30920 and (tmp/'index.html').is_file()
for row in qa['reviewed_figures']:assert sha(tmp/row['source_relative'])==row['sha256']
meta=json.loads((source/'manifest.json').read_bytes());assert meta['visual_acceptance_complete'] is False
os.replace(tmp,d)
receipt=dict(kind='timelearner_complete_frozen_order_temporal_gallery',schema_version=1,renderer_job=original.name,collector_job=j.name,source_root='48ad95433b3cea424863a7af34806f0ccb865416',renderer_controls='7dbad823391f7f557936ff3394f98ef169fc8251',collector_controls='5409925f37ec205ad0369a3cdfa7ef492ebdf47c',primary=primary,bundle_manifest=bm,provenance_primary=proof,representative_visual_review=qa_ref,bundle_members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],gallery_files=copied,gallery_bytes=total,cache_relative=d.relative_to(archive).as_posix(),cache_entrypoint='index.html',expected_trials=64,baseline_trials=8,study_trials=56,model_revision=qa['model_revision'],threshold=0.054353792695896797,per_rotation_counts=dict(TP=1,FP=1,FN=0,TN=6),target_positions=8,reset_policy='reset_per_trial',execution='completed',validity='valid',python_passed=1,all_processes_closed=True,representative_review_count=18,all_figures_manually_reviewed=False,training_completed=False,independent_evaluation=False,scientific_verdict=None,native_primary_dependency='012b8191633c37b4062ec1a1a54aeb9af5f840dd66faabc1dba0256c38022d60',original_source_primary_dependency='64c9d5499c4000ecd686e79731bce4a37ca725a0eb04971850631f6b343f0768')
catalog=archive/'experiments/2026-11-17/fast-profile-wall-budget/frozen-order-gallery-64-elder-a1.json';catalog.parent.mkdir(parents=True,exist_ok=True);assert not catalog.exists();receipt['catalog_relative']=catalog.relative_to(archive).as_posix();catalog.write_text(json.dumps(receipt,indent=2)+'\n');write('result.json',receipt)
