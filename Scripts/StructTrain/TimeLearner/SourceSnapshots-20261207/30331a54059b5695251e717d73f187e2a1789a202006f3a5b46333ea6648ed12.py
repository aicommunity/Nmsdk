from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import collections,hashlib,json
p=PAYLOAD;f=Path(p['base'])/'readbacks'/p['source']/'train/native/train_stopped_state.json';raw=f.read_bytes();data=json.loads(raw);stack=[((),data)];counts=collections.Counter();examples=[];nodes=0
while stack:
 path,v=stack.pop();nodes+=1
 if type(v)is dict:
  if type(v.get('membrane_scales'))is dict:
   scales=v['membrane_scales'];nonunit={k:x for k,x in scales.items()if x!=1};counts['scale_maps']+=1;counts['maps_with_nonunit']+=bool(nonunit);counts.update({'scale_'+str(x):1 for x in set(scales.values())})
   if nonunit and len(examples)<6:examples.append(dict(path='/'.join(map(str,path)),scales=nonunit))
  stack.extend((path+(k,),x)for k,x in v.items()if type(x)in(dict,list))
 elif type(v)is list:stack.extend((path+(i,),x)for i,x in enumerate(v)if type(x)in(dict,list))
assert hashlib.sha256(f.read_bytes()).hexdigest()==hashlib.sha256(raw).hexdigest();print(json.dumps(dict(source=dict(path=str(f),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),containers=nodes,scale_map_counts=dict(counts),nonunit_examples=examples,final_scales=data['capacitance_state']['membrane_scales'],native_calls=0,scope='retained structured capacitance maps in original stopped package, not inferred from C-On declaration')))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'COn-measured-C-map-inventory-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,source=src)))):ip for ip,b,src in [('12','/home/user/Nmsdk-experiments','classic-nsgen-con-jump12-20261130-r2'),('17','/media/user/Data/TimeLearnerRefactor','branch-nsgen-con-m40-20261130-r2')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:2400])
  except BaseException as ex:print(fs[f],str(ex))
