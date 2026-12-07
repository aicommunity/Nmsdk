from pathlib import Path
import os,sys,json,traceback,xml.etree.ElementTree as ET,collections
sys.dont_write_bytecode=True;base=Path('/media/user/Data/TimeLearnerRefactor');actor=base/'source-fourth-prefix-analysis-m40-fq9';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner import prepared_physical_export as export
from Scripts.StructTrain.TimeLearner.runtime import file_record
original=Path('/media/user/Data/Nmsdk-StructTrainExpArchive/operations/timelearner/Windows14-epoch22-recognition-independent-fr58/restored');out=base/'readbacks/direct-import-diagnostic-fr72';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 model_path=original/'original-source/physical-model-DATA.json';runtime=base/'readbacks/original-Windows-DATA-import-fr64/runtime.json';expected_path=original/'runs/conversion/native/model.json';expected=load(expected_path);controls=base/'requests/original-msvc-native-reconversion-fr72';output=base/'readbacks/original-msvc-native-reconversion-fr72';plan=dict(kind='timelearner_prepared_physical_conversion_plan',schema_version=1,source_data=file_record(model_path),runtime_manifest=file_record(runtime),sdk_source=str(base/'source-portable-data-native-fr27'),python_source=str(actor),controls=str(controls),inputs=str(base/'readbacks/original-msvc-native-reconversion-fr72-inputs'),output=str(output),job_id=output.name,conversion_spec=expected['conversion_spec'],reference_amplitudes=expected['reference_amplitudes']);write(out/'plan.json',plan);export.prepare_conversion(out/'plan.json');export.run(controls);actual_path=output/'native/model.json';actual=load(actual_path);differences=[];xml_differences=[];xml_count=[0];attrs=collections.Counter()
 def xml(a,b,path):
  if a.tag!=b.tag:xml_differences.append(dict(path=path,kind='tag',left=a.tag,right=b.tag));return
  for k in set(a.attrib)|set(b.attrib):
   x,y=a.attrib.get(k),b.attrib.get(k)
   if x!=y:attrs[(k,str(x),str(y))]+=1;xml_count[0]+=1
   if x!=y and len(xml_differences)<80:xml_differences.append(dict(path=path,kind='attribute',name=k,left=x,right=y))
  for k in ['text','tail']:
   x,y=getattr(a,k),getattr(b,k)
   if x!=y:xml_count[0]+=1
   if x!=y and len(xml_differences)<80:xml_differences.append(dict(path=path,kind=k,left=(x or '')[:160],right=(y or '')[:160]))
  if len(a)!=len(b):xml_count[0]+=1;xml_differences.append(dict(path=path,kind='child_count',left=len(a),right=len(b)));return
  for i,(x,y)in enumerate(zip(a,b)):xml(x,y,path+'/'+str(i)+':'+x.tag)
 def compare(a,b,path='$'):
  if type(a)!=type(b):differences.append(dict(path=path,kind='type',left=type(a).__name__,right=type(b).__name__));return
  if isinstance(a,dict):
   for k in sorted(set(a)|set(b)):
    if k in ['sha256','native_xml_sha256']:continue
    if k not in a or k not in b:differences.append(dict(path=path+'.'+k,kind='missing'));continue
    compare(a[k],b[k],path+'.'+k)
  elif isinstance(a,list):
   if len(a)!=len(b):differences.append(dict(path=path,kind='length',left=len(a),right=len(b)));return
   for i,(x,y)in enumerate(zip(a,b)):compare(x,y,path+'['+str(i)+']')
  elif a!=b:
   if path.endswith('.native_xml'):xml(ET.fromstring(a),ET.fromstring(b),path)
   else:differences.append(dict(path=path,kind='value',left=str(a)[:180],right=str(b)[:180]))
 compare(expected,actual);write(out/'diagnostic.json',dict(kind='timelearner_original_MSVC_and_native_GCC_conversion_observed_diff',schema_version=1,expected=file_record(expected_path),actual=file_record(actual_path),other_differences=differences,XML_difference_count=xml_count[0],XML_first_differences=xml_differences,XML_distinct_attribute_pairs=[dict(attribute=k,left=x,right=y,count=n)for(k,x,y),n in attrs.items()],hash_fields_excluded_only_for_diagnostic=True,comparison_not_used_to_execute_or_accept_model=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',native_conversion_closed=True,other_difference_count=len(differences),XML_difference_count=xml_count[0],direct_import_still_failed=True,diagnostic_only=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
