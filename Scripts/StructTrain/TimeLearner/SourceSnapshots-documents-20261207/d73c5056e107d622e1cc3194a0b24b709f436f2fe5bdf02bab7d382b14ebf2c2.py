from pathlib import Path,PureWindowsPath
import datetime,json,os,shutil,sys,hashlib
sys.dont_write_bytecode=True
root=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-cap24-short-cadence-pair-fc14');fig=out/'scientific-figures';qa=json.loads((out/'visual-review-progress.json').read_bytes());assert qa['all_PNG_reviewed'] and len(qa['reviewed'])==32
names=set()
for r in qa['reviewed']:
 p=fig/PureWindowsPath(r['path']).name;v=file_record(p);assert v['sha256']==r['sha256'] and v['size']==r['size'];assert p.name not in names;names.add(p.name)
assert names=={p.name for p in fig.glob('*.png')}
for policy,size,sha in [('reset',16994,'c5d2550e297ba974278e9bc7df4e0991ec102eee1cad7c3ffd59bc9e04d758bc'),('preserve',31003,'2306fefb860f3fd764a04b809a05b560c67b4b5cff727605c8493b8de676f464')]:
 p=out/(policy+'-primary-catalog.json');v=file_record(p);assert v['sha256']==sha and v['size']==size
qa.update(kind='timelearner_cap24_short_cadence_pair_visual_review',reviewed_PNG=32,observations=16,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),actual_inputs_soma_curves_and_output_events_readable=True,full_signal_range_and_full_time_positive_views_both_reviewed=True,all_PNG_reviewed=True,scientific_verdict=None);(out/'visual-review.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for src,dst in [(Path(os.environ['TEMP'])/'timelearner-render-cap24-short-pair-fc14.py','prepare-and-restore.py'),(Path(os.environ['TEMP'])/'timelearner-render-cap24-short-pair-finish-fc15.py','renderer.py'),(root/'Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py','plot_algorithm_trials.py'),(Path(__file__),'pack-producer.py')]:shutil.copyfile(src,out/dst)
files={p.relative_to(out).as_posix():p for p in fig.iterdir()if p.is_file()}
assert len(files)==66
for policy in ['reset','preserve']:
 for i in range(8):
  p=out/policy/'restored/job/native'/('trial-'+str(i)+'.json');files[p.relative_to(out).as_posix()]=p
for name in ['reset-primary-catalog.json','preserve-primary-catalog.json','restoration.json','render-result.json','visual-review.json','visual-review-progress.json','prepare-and-restore.py','renderer.py','plot_algorithm_trials.py','pack-producer.py','scientific-figure-sources.json']:files[name]=out/name
packed=create_native_bundle(files,out/'packed-figures',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_cap24_short_cadence_pair_scientific_gallery',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed-figures'/n)for n in ['bundle.json','primary.tar.xz']},reviewed_PNG=32,source_observations=16,new_native_calculation=False,whole_matrix_closed=False,scientific_verdict=None);(out/'figures-pack-result.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
