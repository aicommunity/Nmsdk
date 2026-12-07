from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,shutil
p=Path('/home/user/Nmsdk-experiments/allpositions128-native9-independent-fr759/native9/build/CMakeCache.txt');keys=('CMAKE_COMMAND:','CMAKE_MAKE_PROGRAM:','CMAKE_CXX_COMPILER:','CMAKE_C_COMPILER:','CMAKE_BUILD_TYPE:','CMAKE_TOOLCHAIN_FILE:','CMAKE_HOME_DIRECTORY:','CMAKE_PREFIX_PATH:','CMAKE_CXX_FLAGS:','CMAKE_CXX_FLAGS_RELEASE:','NMSDK_','RDK_','BUILD_TESTING:','Qt5','Qt6','VCPKG_','CMAKE_INSTALL_PREFIX:');values={line.split('=',1)[0]:line.split('=',1)[1]for line in p.read_text(errors='replace').splitlines()if line.startswith(keys)and'='in line};print(json.dumps(dict(cache=str(p),values=values,free_bytes=shutil.disk_usage(p).free)))
'''
print(json.dumps(remote('Worker4-native9-known-build-cache-profile','4',s))[:6500])
