from pathlib import Path
import os,json,hashlib,datetime,sys,shutil
sys.dont_write_bytecode=True
root=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
b=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-Branch32-scientific-fj10');p=b/'pairs/r0-short-fj17';m=json.loads((p/'scientific-figures/manifest.json').read_bytes());assert len(m['figures'])==16;reviewed=[];images=set()
for row in m['figures']:
 o=json.loads((p/row['source_observation']['path']).read_bytes());assert row['frequency_hz']==o['frequency_hz']==2000 and row['soma_count']==1 and o['valid']and o['complete']and not o['censored'];assert row['positive_full_view']['full_observation_window']
 for record in row['files']+row['positive_full_view']['files']:
  f=p/'scientific-figures'/record['name'];r=file_record(f);assert r['size']==record['bytes']and r['sha256']==record['sha256'];images.add(record['name'])
  if f.suffix=='.png':
   data=f.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n';width=int.from_bytes(data[16:20],'big');height=int.from_bytes(data[20:24],'big');assert width>=1200 and height>=600;reviewed.append(dict(relative_path=f.relative_to(p).as_posix(),bytes=r['size'],sha256=r['sha256'],width=width,height=height))
assert len(reviewed)==32 and len(images)==64
qa=dict(kind='timelearner_Branch32_r0_short_scientific_visual_review',schema_version=1,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),reviewed_PNG=32,reviewed=reviewed,source_observations=16,all64_image_hashes_verified=True,all32_PNG_actually_viewed=True,all_headings_axes_and_curves_readable=True,actual_input_output_events_overlaid=True,negative_and_positive_full_windows_retained=True,target_first_initial_trial_native_reset_in_both_cases=True,full32_case_visual_acceptance=False,new_simulation=False,scientific_verdict=None);(p/'visual-review.json').write_bytes((json.dumps(qa,indent=2)+'\n').encode());shutil.copyfile(Path(os.environ['TEMP'])/'timelearner-QA-pack-Branch32-r0-short-fl6.py',p/'QA-pack-recipe.py');shutil.copyfile(b/'projection-catalog.json',p/'projection-catalog.json')
files={x.relative_to(p).as_posix():x for d in ['scientific-figures','observations']for x in(p/d).rglob('*')if x.is_file()}
for f in p.iterdir():
 if f.is_file():files[f.name]=f
bundle=create_native_bundle(files,p/'packed-reviewed-fl6',dictionary_bytes=8*1024**2,deduplicate_content=True);r=dict(kind='timelearner_Branch32_r0_short_reviewed_gallery_producer',schema_version=1,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],reviewed_PNG=32,observations=16,objects={n:file_record(p/'packed-reviewed-fl6'/n)for n in ['bundle.json','primary.tar.xz']},new_simulation=False);(p/'pack-result-fl6.json').write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(r))
