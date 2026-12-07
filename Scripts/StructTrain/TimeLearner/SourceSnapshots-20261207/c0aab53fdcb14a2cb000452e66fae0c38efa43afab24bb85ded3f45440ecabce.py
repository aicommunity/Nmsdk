from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess,shutil
p=Path('/home/user/Nmsdk-experiments/allpositions128-native9-independent-fr759/native9/build/CMakeCache.txt')
keys=('CMAKE_COMMAND:','CMAKE_MAKE_PROGRAM:','CMAKE_CXX_COMPILER:','CMAKE_C_COMPILER:','CMAKE_BUILD_TYPE:','CMAKE_TOOLCHAIN_FILE:','CMAKE_HOME_DIRECTORY:','CMAKE_PREFIX_PATH:','CMAKE_CXX_FLAGS:','CMAKE_CXX_FLAGS_RELEASE:','NMSDK_','RDK_','BUILD_TESTING:','Qt5','Qt6','VCPKG_','CMAKE_INSTALL_PREFIX:','FETCHCONTENT_')
values={l.split('=',1)[0]:l.split('=',1)[1]for l in p.read_text().splitlines()if l.startswith(keys)and'='in l}
print(json.dumps(dict(cache=str(p),values=values,free_bytes=shutil.disk_usage(p).free,cmake_installed=shutil.which('cmake'),gtest=[str(x)for x in [Path('/usr/src/googletest'),Path('/usr/src/gtest')]if x.exists()])))
'''
r=remote('physical-snapshot-build-profile-worker4','4',s,timeout=45);(T/'tl-physical-snapshot-build-profile-worker4-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
