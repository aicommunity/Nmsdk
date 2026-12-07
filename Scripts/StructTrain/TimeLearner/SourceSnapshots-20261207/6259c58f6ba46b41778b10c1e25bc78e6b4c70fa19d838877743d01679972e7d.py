from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,shutil,subprocess
root=Path('/home/user/Nmsdk');B=Path('/home/user/Nmsdk-experiments');data={x:shutil.which(x)for x in ['cmake','ninja','g++','qmake','qmake6','pkg-config']};data['headers']={n:Path(p).exists()for n,p in [('Qt5','/usr/lib/x86_64-linux-gnu/cmake/Qt5/Qt5Config.cmake'),('Qt6','/usr/lib/x86_64-linux-gnu/cmake/Qt6/Qt6Config.cmake'),('gtest','/usr/lib/x86_64-linux-gnu/cmake/GTest/GTestConfig.cmake'),('boost','/usr/lib/x86_64-linux-gnu/cmake/Boost-1.74.0/BoostConfig.cmake')]};data['source']=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip();data['runtime_candidates']=[str(x)for x in B.glob('**/NeuroModelerConsole')if 'readbacks'in x.parts][:12];data['build_candidates']=[str(x)for x in B.glob('**/CMakeCache.txt')][:12];data['no_source_or_job_change']=True;print(json.dumps(data))
'''
print(json.dumps(remote('Worker4-additional-profile-fixture-build-readiness','4',s,timeout=110))[:2800])
