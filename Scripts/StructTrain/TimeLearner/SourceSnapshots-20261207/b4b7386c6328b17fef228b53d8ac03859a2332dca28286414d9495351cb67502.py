from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,re
p=Path('/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130/Rdk/Core/Engine/UContainer.cpp');lines=p.read_text(errors='replace').splitlines();out={}
for needle in ['UContainer::GetComponentByIndex','UContainer::GetComponentsList','UContainer::GetNumComponents']:
 for i,l in enumerate(lines):
  if needle in l:out[needle]=dict(line=i+1,source='\n'.join(lines[i:i+30]));break
print(json.dumps(out))
'''
print(remote('Rdk-component-index-membership-contract','12',s))
