from pathlib import Path
import json,sys,os,traceback
sys.dont_write_bytecode=True
HOST='Worker4';source=Path('/home/user/Nmsdk');sys.path.insert(0,str(source));original=Path('/home/user/Nmsdk-experiments/Structured-runtime-and-Branch-import-worker4-fr193');out=original.parent/(original.name+'-primary-fr201');out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
try:
 terminal=load(original/'terminal.json');assert terminal['execution']=='completed';assert terminal.get('all16_full_responses_preserved',terminal.get('all8_full_responses_preserved'))is True;files={'original/'+p.relative_to(original).as_posix():p for p in original.rglob('*')if p.is_file()and not p.is_symlink()};files['coordinator.py']=Path(__file__);inventory=[]
 for manifest in original.rglob('loaded-files.json'):
  records=load(manifest);r=load(manifest.parent/'result.json');assert r['execution']=='completed'and r['returncode']==0 and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured';assert inspect(manifest.parent/'contained')['all_processes_closed']
  for record in records:
   p=Path(record['path']);assert file_record(p)==record;member='actual-native-loaded-bytes/'+record['sha256'];files[member]=p;inventory.append(dict(process=str(manifest.relative_to(original)),record=record,primary_member=member))
 assert len(list(original.rglob('loaded-files.json')))==2;write(out/'loaded-files-inventory.json',inventory);files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);producer=dict(kind='timelearner_original_cross_compiler_DATA_closed_primary',schema_version=1,host=HOST,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},observations=8,all_full_responses_preserved=True,all_actual_native_loaded_bytes_preserved=True,native_processes_closed=True,new_Train=False,new_calibration=False,independent_reader_pending=True,scientific_verdict=None)
 if HOST=='M40':
  from Scripts.StructTrain.TimeLearner.external_archive import store
  nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');producer['objects']={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};catalog=nas/'experiments/2026-11-27/Original-MSVC-Classic-direct-GCC-primary-fr201.json';write(catalog,producer);write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),members=len(packed['members'])))
 else:write(out/'producer-result.json',producer);write(out/'terminal.json',dict(execution='completed',members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
