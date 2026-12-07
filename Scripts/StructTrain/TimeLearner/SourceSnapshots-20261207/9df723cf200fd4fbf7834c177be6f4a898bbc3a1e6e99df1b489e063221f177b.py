import sys,os,json,concurrent.futures,datetime
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
scripts={'17':'''import json,sys,subprocess
from pathlib import Path
sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='M40-corrected-ClassicNs-Rs-legacy-Train-20261204-r1';O=Path('/media/user/Data/TimeLearnerRefactor/readbacks')/j;W=Path('/home/user/TimeLearnerCadenceOutputs')/j
r=dict(parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
for role in ['ClassicNsLegacy','ClassicRsLegacy']:
 g=W/role/'process/contained'
 if (g/'owned-unit.json').is_file():r[role]=inspect(g)
print(json.dumps(r))
''','12':'''import json,sys
from pathlib import Path
sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
D=Path('/home/user/TimeLearnerCadenceOutputs/Jump12-matched-ClassicRs-legacy-native-Train-20261204-r4/ClassicRsLegacy/native/matched-training/Classic-Rs/legacy');i=json.loads((D/'final-neuron-identity.json').read_bytes());r=json.loads((D/'raw-final-state.json').read_bytes());assert i['valid']and i['sha256']==canonical_model_sha256(i['model'])
e={'$.Dendrite'+str(n+1)+'_'+str(v)+'.ExcSynapse'+str(k)+':Input'for n,v in enumerate(r['lengths'])for k in range(1,r['synapses'][n]+1)};a={v['target']for v in i['model']['bindings']if v.get('kind')=='stimulus_port'and v.get('source')=='burst'and '.ExcSynapse'in v['target']and v['target'].endswith(':Input')}
print(json.dumps(dict(model_revision=i['sha256'],expected=len(e),actual=len(a),extra=sorted(a-e),missing=sorted(e-a),nominal_tip_only_routing_valid=a==e,source=file_record(D/'final-neuron-identity.json'))))
'''}
def run(item):
 ip,s=item;r=remote('corrected-science-and-original-routing-'+ip+'-20261204',ip,s,timeout=45);(T/('tl-corrected-science-and-original-routing-'+ip+'-20261204.json')).write_text(json.dumps(r,indent=2),'utf8')
 if ip=='17':
  out={k:v for k,v in r.items()if k in ['parent','failure.json']}
  for role in ['ClassicNsLegacy','ClassicRsLegacy']:
   if role in r:out[role]=dict(all_closed=r[role]['all_processes_closed'],reason=r[role]['reason'],kernel={k:r[role]['state'].get(k)for k in ['MainPID','ActiveState','InvocationID']})
  return dict(ip=ip,result=out)
 return dict(ip=ip,result=r)
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for r in ex.map(run,scripts.items()):print(json.dumps(r))
