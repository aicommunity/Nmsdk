import json,hashlib,sys,collections
from pathlib import Path
q=json.loads((Path(__file__).parent/'request.json').read_bytes());sys.path.insert(0,q['source']);out=Path(q['output'])
from Scripts.StructTrain.TimeLearner.native_evidence import parse_json_bytes
categories=('native_xml','identity','class_definitions','derived_image_definition','caches','storage_images','primary_blobs','nested_source_state')
rows=[]
for rec in q['input_files']:
 p=Path(rec['path']);raw=p.read_bytes();assert len(raw)==rec['bytes'] and hashlib.sha256(raw).hexdigest()==rec['sha256']
 value=parse_json_bytes(raw);counts={n:collections.Counter() for n in categories};sizes={n:{} for n in categories};keys=collections.Counter();derived_names=set();kinds=collections.Counter()
 def add(category,v):
  # Canonical projection is explicitly distinct from Qt producer raw serialization.
  encoded=json.dumps(v,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode('utf-8');sha=hashlib.sha256(encoded).hexdigest()
  counts[category][sha]+=1;sizes[category][sha]=len(encoded)
 def visit(v,path=()):
  if isinstance(v,dict):
   if v.get('kind')=='derived_image':add('derived_image_definition',v);derived_names.add(v.get('name',''))
   if type(v.get('kind')) is str:kinds[v['kind']]+=1
   for k,x in v.items():
    keys[k]+=1
    if k in ('native_xml','identity','class_definitions','caches','storage_images','primary_blobs'):add(k,x)
    if k in ('source_state','source_candidate','source_calibrated_state','source_recognition_state','source_learned_state','source_recognition','source_solo'):add('nested_source_state',x)
    visit(x,path+(k,))
  elif isinstance(v,list):
   for i,x in enumerate(v):visit(x,path+(i,))
 visit(value)
 stats={}
 for n in categories:
  total=sum(count*sizes[n][sha] for sha,count in counts[n].items());unique=sum(sizes[n].values())
  stats[n]=dict(occurrences=sum(counts[n].values()),unique_values=len(counts[n]),canonical_referenced_bytes=total,canonical_unique_bytes=unique,canonical_repeated_bytes=total-unique)
 assert p.read_bytes()==raw
 if 'PostTune' in p.name:assert stats['nested_source_state']['occurrences']==2
 rows.append(dict(input_name=p.name,source_bytes=rec['bytes'],source_sha256=rec['sha256'],categories=stats,derived_image_names=sorted(derived_names),cache_related_keys={k:v for k,v in keys.items() if 'cache' in k.lower()},state_related_keys={k:v for k,v in keys.items() if k.startswith('source_')},document_kinds=dict(kinds)))
report=dict(kind='recording_actual_model_input_anatomy',schema_version=1,execution='completed',inputs=len(rows),rows=rows,all_source_hashes_verified=True,scope='Four actual nmrec Train/PostTune inputs. Canonical JSON projection values, counted per input. Nested categories overlap and MUST NOT be summed. Not producer raw-object or compressed storage savings. Derived-image definitions identify private classes; caches remain inside model identity and are not omitted.',full_R1_R4_acceptance=False,scientific_verdict=None)
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
