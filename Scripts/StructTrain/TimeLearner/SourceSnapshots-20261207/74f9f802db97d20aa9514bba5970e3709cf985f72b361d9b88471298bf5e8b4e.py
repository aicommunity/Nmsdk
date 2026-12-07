from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,hashlib,time,sys
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/generated-catalogue-capture-20261130';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import resolve
arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');cat=arc/'experiments/2026-11-30/Elder-ClassicRs-pair-actual-Test-primary-20261130.json';assert file_record(cat)['sha256']=='b5a37572fdfbbcf28d89ca5432de42b8eb36c6ec55b06fa205065698addeff57';b=json.loads(resolve(json.loads(cat.read_bytes())['bundle'],arc).read_bytes());rows=[]
for name in ['candidate-Classic-Rs','baseline-Classic-Rs']:
 root=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4')/(name+'-frozen-test');files=list((root/'input/source').glob('*.json'));assert len(files)==1;p=files[0];rec=file_record(p);member='source-2/'+name+'-frozen-test/'+p.relative_to(root).as_posix();assert b['members'][member]==dict(bytes=rec['size'],sha256=rec['sha256']);t=time.monotonic();v=json.loads(p.read_bytes());parse=time.monotonic()-t
 def size(x):return len(json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8'))
 n=v['neuron'];rows.append(dict(case=name,source=rec,json_parse_seconds=parse,top_level_bytes={k:size(x)for k,x in v.items()},neuron_fields={k:dict(type=type(x).__name__,bytes=size(x),items=len(x)if type(x)in(dict,list)else None)for k,x in n.items()},node_count=len(n['graph']['identity']['model']['nodes']),new_native_calls=0));del v,n
print(json.dumps(dict(cases=rows,scope='Measured existing physical DATA transport, not a numerical algorithm benchmark',source_catalogue=file_record(cat),new_native_calls=0)))
'''
r=remote('Saved-Rs-physical-model-transport-size4','4',s,timeout=55);print(json.dumps(r)[:3700])
