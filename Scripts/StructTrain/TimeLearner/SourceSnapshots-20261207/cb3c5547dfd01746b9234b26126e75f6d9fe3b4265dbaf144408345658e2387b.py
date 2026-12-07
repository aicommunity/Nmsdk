from pathlib import Path
import importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(p)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';n='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/Classic-cap8-physical-projection-dz13';o=b/'jobs'/c.name;load=lambda p:json.loads(p.read_bytes())
assert not live(api,k,load(c/'owner.json'))and load(c/'terminal.json')['physical_projection_complete']and load(c/'process-result.json')['all_processes_closed']
assert all(not live(api,k,load(p))for p in(c/'process').rglob('owned-process.json'))
source=o/'physical-model-DATA.json';assert file_record(source)['sha256']=='c59a598667418354f32085ce2d0681df01add8c08ec5113bd1acf23ae29a1280'
files={}
for prefix,root in [('physical-projection-job',o),('physical-projection-controls',c)]:
 for p in sorted(root.rglob('*')):
  relative=p.relative_to(root)
  if '.git'in relative.parts or p.suffix.lower()=='.ps1':continue
  assert not p.is_symlink()and not p.is_junction()
  if p.is_file():files[prefix+'/'+relative.as_posix()]=p
q=b/'controls/Classic-cap8-native-conversion-after-cap24-dz21/controls.bundle';assert file_record(q)['sha256']=='5736ceff20c0526d4b84f6f7068671a23072f777bcd667a21eded3a025ef3196';files['queued-native-conversion-controls.bundle']=q
assert sum(p.stat().st_size for p in files.values())<256*1024**2
out=b/'jobs/Classic-cap8-physical-projection-primary-dz25';assert not out.exists();out.mkdir();packed=create_native_bundle(files,out/'packed',dictionary_bytes=32*1024**2,deduplicate_content=True)
r=dict(kind='timelearner_Classic_cap8_complete_physical_projection_primary_bundle',schema_version=1,objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},members=len(files),source_model_revision='b82b884e18fb1871a1db8d6925586c2e50946cb073598d7726b8bcf79c938e56',physical_DATA=file_record(source),source_original_training_outcome='budget_exhausted',source_unchanged=True,native_import_verified=False,no_Train_or_Test=True,scientific_verdict=None);(out/'pack-result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
