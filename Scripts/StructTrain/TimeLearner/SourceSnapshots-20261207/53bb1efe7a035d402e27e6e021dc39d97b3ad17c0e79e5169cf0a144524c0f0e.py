from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess,shutil
out=dict(os_release=Path('/etc/os-release').read_text(),packages={},sudo_noninteractive=subprocess.run(['sudo','-n','true'],capture_output=True,text=True).returncode,known_cache_paths={p:Path(p).exists()for p in ['/home/user/Nmsdk-build-tools/cmake-3.28.4/cmake/data/bin/cmake','/usr/lib/x86_64-linux-gnu/cmake/Qt6Core/Qt6CoreConfig.cmake','/home/user/Nmsdk-operators/native-recorded-inputs-fr741']})
for pkg in ['qtbase5-dev','qt6-base-dev','libboost-all-dev','libgtest-dev','libqt5svg5-dev']:
 p=subprocess.run(['dpkg-query','-W','-f=${Status} ${Version}',pkg],capture_output=True,text=True);out['packages'][pkg]=dict(rc=p.returncode,value=p.stdout)
print(json.dumps(out))
'''
print(json.dumps(remote('Worker4-real-package-and-sudo-readiness','4',s))[:2500])
