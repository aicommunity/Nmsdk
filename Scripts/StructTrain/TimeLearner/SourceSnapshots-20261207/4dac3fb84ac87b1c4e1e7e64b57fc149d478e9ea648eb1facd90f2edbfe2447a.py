from tl_data4_ops_20261206 import *
c='''from pathlib import Path
import sys,json
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner import external_archive as ar
AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');d=json.loads((AR/'maintenance/2026-12-06/host-4-closed-result-pack-a1.json').read_bytes());r=[]
for c in d['cases']:
 if 10000<c['expanded_bytes']<128*1024**2 and c['files']>=10 and any('branch'in p.lower()for p in c['original_source_roots'].values()):
  idx=json.loads(ar.resolve(c['package_files']['bundle/bundle.json'],AR).read_bytes());native=[n for n in idx['members']if any(x in n.lower()for x in('waveform','native/','native.csv','observation','somapotential'))];r.append(dict(case=c['case'],roots=c['original_source_roots'],bytes=c['expanded_bytes'],files=c['files'],native=native[:8]))
print(json.dumps(r[:20]))
''';x=remote(17,c);save('tl-data4-host4-real-restoration-candidates-20261207.json',x);print(json.dumps(x,ensure_ascii=False))
