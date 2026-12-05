"""Read exact existing Ninja compile commands; do not build or run models."""
import hashlib,json,subprocess
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control')
build=Path(r'C:\Projects\nmsdk-axone-builds\d4bd4bea-arbor-local-sequence-release-01')
sdk=Path(r'C:\Projects\nmsdk-axone-sdks\d4bd4bea')
out=ctl/'arbor-compiler-context-215-01';assert not out.exists();out.mkdir()
names=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborLocalSequence.cpp',
       'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp']
cache=build/'CMakeCache.txt';before=cache.read_bytes()
rows=json.loads(subprocess.check_output([r'C:\Qt\Tools\Ninja\ninja.exe','-t','compdb'],cwd=build,creationflags=0x08000000))
selected=[]
for name in names:
    matches=[r for r in rows if Path(r['file']).resolve()==(sdk/name).resolve()]
    assert len(matches)==1,(name,len(matches))
    selected.append(dict(workspace_path=name,**matches[0]))
assert cache.read_bytes()==before
result=dict(kind='axone_existing_compiler_command_readback',complete=True,models_executed=False,compiler_executed=False,
    context_root='d4bd4bea44b3b29f1e97b5d99fcd6fe6570067ad',source_root=str(sdk),build_root=str(build),
    cache=dict(path=str(cache),bytes=len(before),sha256=hashlib.sha256(before).hexdigest()),commands=selected)
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
for row in selected:print(row['workspace_path']+'\n'+row['command'][:1000])
