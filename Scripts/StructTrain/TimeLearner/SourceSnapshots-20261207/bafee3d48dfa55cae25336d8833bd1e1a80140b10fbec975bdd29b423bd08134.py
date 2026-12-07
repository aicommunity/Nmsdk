from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
D=Path('/media/user/Data/TimeLearnerRefactor/readbacks/M40-additional-storage-profile-three-native-fixtures-20261130/profiles');p=next(D.glob('*.json'));v=json.loads(p.read_bytes());g=v['graph'];print(json.dumps(dict(profile=p.name,root_keys=list(v),graph_keys=list(g),graph_identity_keys=list(g.get('identity',{})),metadata=v['metadata'],profiles=[x.name for x in D.glob('*.json')])))
'''
print(json.dumps(remote('M40-profile-actual-archive-graph-schema','17',s))[:2600])
