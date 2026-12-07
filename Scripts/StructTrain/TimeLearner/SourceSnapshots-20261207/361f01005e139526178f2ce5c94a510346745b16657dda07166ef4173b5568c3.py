from pathlib import Path
import sys,os,ast,json,hashlib,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));sys.path.insert(0,str(R))
from tl_remote_api_20261130 import control_dispatch
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
job='Elder-final-direct-PostTune-GUI16-retirement-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
repos={'root':(R,'c1d0173582e1a07924c044c875ee96c6ffe879c5',['Scripts/audit-probes/']),
 'PulseLib':(Path('E:/Science-Repo/pulselib-capacitance-acceptance'),'025652b1fbe94094edd2a44328c46ed02aeac9b9',['Core/NNeuronPostTrainTune.cpp','Core/NNeuronPostTrainTune.h']),
 'Rdk':(Path('E:/Science-Repo/rdk-class-image-portability'),'33e9b664306b49ad93d2fd7886c249f1026407fa',['GUI/Qt/UModernDiagramLinkRouter.cpp','GUI/Qt/UModernDiagramLinkRouter.h','GUI/Qt/UModernDiagramScopePath.h','GUI/Qt/UModernDiagramExternalSinkLayout.h','Tests/Unit/GUI/Test_UModernDiagramLinkRouter.cpp','Tests/Unit/GUI/Test_UModernDiagramScopePath.cpp'])}
for name,(repo,sha,scope) in repos.items():
 p=build_projection(repo,sha,scope,C/(name+'.pack'));p['pack']['path']=name+'.pack';(C/(name+'-projection.json')).write_text(json.dumps(p,indent=2)+'\n','utf8')
(C/'dependency.json').write_bytes((T/'tl-final-component-Elder-GTest-physical-namespace-20261205.json').read_bytes())
worker=(T/'tl_direct_component_retirement_worker_20261205.py').read_bytes();ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker)
q=dict(kind='timelearner_extracted_probe_retirement_direct_component_gate',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/timelearner-refactor',actor='/home/user/timelearner-refactor/operators/matched-physical-485c2ee51047-20261204',actor_commit='485c2ee51047cc7fc4931d96ce7c1eb20835f9a1',worker_sha256=hashlib.sha256(worker).hexdigest(),source_commits={n:s[1] for n,s in repos.items()},projection_scope={n:s[2] for n,s in repos.items()},purpose='Actual unchanged13 Rdk GUI+3 PostTune/router cases after removal of only old extracted translation-unit generator; production standalone CMake, no local tests/no Train. Elder1.5GiB disk floor,64MiB new outputs,1536MiB Main/cgroup, serial compiler. Existing physical GoogleTest242 files3.94MB exactly hashed; broken old Git alternates preserved, no upstream commit integrity claim; full dependency archive pending.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('11',q['base'],job,C,memory=1536*1024**2,wall=1500)
(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
