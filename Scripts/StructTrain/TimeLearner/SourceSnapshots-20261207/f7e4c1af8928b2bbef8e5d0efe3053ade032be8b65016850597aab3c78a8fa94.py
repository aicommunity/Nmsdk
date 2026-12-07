from pathlib import Path
import hashlib,importlib.util,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();load=lambda p:json.loads(p.read_bytes())
try:
 c=b/'controls/Classic-third-pulse-figures-do13';assert not live(api,k,load(c/'owner.json'))and all(not live(api,k,load(p))for p in c.rglob('owned-process.json'))
 terminal=load(c/'terminal.json');assert terminal['all_render_processes_closed'];assert len(list((c/'cache').glob('*.png')))==16
 manifest=load(c/'cache/manifest.json');assert len(manifest['figures'])==8
 for r in manifest['figures']:
  assert r['soma_count']==4
  for f in r['files']+r['positive_full_view']['files']:
   p=c/'cache'/f['name'];actual=file_record(p);assert actual['sha256']==f['sha256']and actual['size']==f['bytes']
 files={}
 for p in c.rglob('*'):
  if '.git'in p.relative_to(c).parts:continue
  assert not p.is_symlink()and not p.is_junction()
  if p.is_file():files['producer/'+p.relative_to(c).as_posix()]=p
 assert sum(p.stat().st_size for p in files.values())<128*1024**2
 out=b/'controls/Classic-third-pulse-figures-archive-do15';assert not out.exists();out.mkdir();bundle=create_native_bundle(files,out/'package',dictionary_bytes=8*1024**2,deduplicate_content=True)
 result=dict(kind='timelearner_Classic_third_pulse_Russian_figure_package',schema_version=1,primary=file_record(out/'package/primary.tar.xz'),bundle=file_record(out/'package/bundle.json'),members=len(files),expanded_bytes=bundle['expanded_bytes'],figures=8,PNG_files=16,trial_soma_pairs=32,source_native_primary_sha256='c403dd213f872596dc7d01de2fc2bec5babd744a3ff10074bbd094d2edfa837c',image_bytes_verified=True,all_render_processes_closed=True,visual_acceptance_complete=False,scientific_verdict=None)
 (out/'terminal.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps(result))
except BaseException as error:print(json.dumps(dict(operation_error=str(error),traceback=traceback.format_exc())))
