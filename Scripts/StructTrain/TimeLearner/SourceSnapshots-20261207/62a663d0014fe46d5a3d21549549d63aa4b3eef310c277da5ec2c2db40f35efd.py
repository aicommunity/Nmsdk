from pathlib import Path
import json,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');r=json.loads((b/'controls/windows-branch-count-m4-a3/runtime.json').read_bytes());out=dict(compiler=r['compiler'],sdk_source=json.loads((b/'controls/windows-branch-count-m4-a3/specification.json').read_bytes())['sdk_source'],caches={})
 keys={'CMAKE_COMMAND','CMAKE_CACHEFILE_DIR','CMAKE_HOME_DIRECTORY','CMAKE_GENERATOR','CMAKE_CXX_COMPILER','CMAKE_MAKE_PROGRAM','CMAKE_TOOLCHAIN_FILE','CMAKE_PREFIX_PATH','CMAKE_BUILD_TYPE','Qt5_DIR','Qt5Core_DIR','GTest_DIR','gtest_SOURCE_DIR','googletest_SOURCE_DIR','FETCHCONTENT_BASE_DIR','CMAKE_GENERATOR_PLATFORM','CMAKE_GENERATOR_TOOLSET'}
 for folder in ('build-terminal-physical-data8-win-a5','build-terminal-physical-data8-a5','build'):
  p=b/folder/'CMakeCache.txt'
  if p.exists():
   values={}
   for line in p.read_text(encoding='utf-8',errors='replace').splitlines():
    if not line or line.startswith(('#','//')) or '=' not in line or ':' not in line.split('=',1)[0]:continue
    key=line.split(':',1)[0]
    if key in keys:values[key]=line.split('=',1)[1]
   out['caches'][str(p)]=values
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
