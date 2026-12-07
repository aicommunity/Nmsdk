import hashlib,json,shutil,subprocess,sys
from pathlib import Path
source=Path('C:/Projects/TimeLearnerWorker/source-n1-geometry-full-win-a1')
original=Path('C:/Projects/TimeLearnerWorker/jobs/windows-n1-geometry-full-sdk-build-a1')
stage=Path('C:/Projects/TimeLearnerWorker/metadata/windows-n1-closed-build-audit-a1')
assert not stage.exists();stage.mkdir(parents=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
files=[]
for p in original.rglob('*'):
 assert not p.is_symlink() and not p.is_junction()
 if p.is_file():files.append(p)
records={p.relative_to(original).as_posix():sha(p) for p in sorted(files)}
(stage/'producer.py').write_bytes(subprocess.check_output(['git','-C',str(source),'cat-file','blob',sys.argv[1]]))
result=json.loads((original/'build-result.json').read_bytes())
assert result['returncode']==0 and result['execution']=='descendants_remaining' and result['all_processes_closed']
worker=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py'
runtime=Path('C:/Projects/TimeLearnerWorker/runtime-n1-geometry-full-win-a1')
spec=dict(kind='timelearner_closed_windows_build_audit',schema_version=1,source_root=source.as_posix(),source_commit='fcfd8bdff149c14cbe67149e996945d122bf954d',namespace_git_blob='d0607a99a7a3c5ce4673317065525a705a9bd5d8',expected_source_files=4096,original_build_output=original.as_posix(),runtime_root=runtime.as_posix(),installed_dependencies='C:/Projects/TimeLearnerWorker/build-a4/vcpkg_installed',output_root='C:/Projects/TimeLearnerWorker/jobs/windows-n1-geometry-closed-build-audit-a1',worker_sha256=sha(worker),original_records=records,expected_targets={n:sha(runtime/n) for n in ('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe')})
raw=(json.dumps(spec,indent=2)+'\n').encode();(stage/'audit-specification.json').write_bytes(raw)
blob=subprocess.check_output(['git','-C',str(source),'hash-object','-w','--stdin'],input=raw).decode().strip()
for p in files:
 d=stage/'original-build'/p.relative_to(original);d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,d);assert sha(d)==records[p.relative_to(original).as_posix()]
(stage/'metadata.json').write_text(json.dumps(dict(specification_git_blob=blob,original_records=len(records),original_execution=result['execution'],all_original_processes_closed=True,source_or_runtime_updated=False),indent=2)+'\n',encoding='utf-8')
subprocess.run(['git','init','--quiet',str(stage)],check=True)
subprocess.run(['git','-C',str(stage),'config','core.autocrlf','false'],check=True)
subprocess.run(['git','-C',str(stage),'add','.'],check=True)
subprocess.run(['git','-C',str(stage),'-c','user.name=TimeLearner worker','-c','user.email=timelearner@localhost','commit','--quiet','-m','Preserve original closed N1 SDK build and declare independent output audit'],check=True)
commit=subprocess.check_output(['git','-C',str(stage),'rev-parse','HEAD']).decode().strip()
pack=stage.parent/(stage.name+'.pack')
with pack.open('xb') as out:subprocess.run(['git','-C',str(stage),'pack-objects','--stdout','--revs'],input=(commit+'\n').encode(),stdout=out,check=True)
print(json.dumps(dict(repository=stage.as_posix(),commit=commit,pack_path=pack.as_posix(),bytes=pack.stat().st_size,sha256=sha(pack),specification_git_blob=blob,original_records=len(records),native_tests_executed=False)))
