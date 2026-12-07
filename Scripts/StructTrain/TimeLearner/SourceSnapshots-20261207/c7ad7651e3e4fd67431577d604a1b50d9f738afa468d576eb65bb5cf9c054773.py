from pathlib import Path
import ctypes as C,json,os,shutil,sys,time
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
base=Path('C:/Projects/TimeLearnerWorker');bundle=base/'jobs/windows-count-closed-primary-collection-a1/primary-bundle/bundle.json';archive=bundle.with_name('primary.tar.xz');before=file_record(archive);assert before['size']==46751168 and before['sha256']=='ead9ece2ef1b47f64ead31aace912e8e743ef3b0929dd00c602ca14564ae42ca'
output=Path(d['output']).resolve(strict=True);cache=output/'verified-restore';assert not cache.exists();start=time.monotonic();restoration=restore_native_bundle(bundle,cache,compatibility=RETAIN_ALIASES)
assert restoration['archive_members_verified']==3118 and restoration['retained_regular_files']==3118 and not restoration['source_archive_modified'] and not restoration['native_execution_attested']
assert file_record(archive)==before
cache=cache.resolve(strict=True);assert cache.is_relative_to(output) and cache.parent==output and cache.name=='verified-restore','disposable_restoration_cache_scope'
shutil.rmtree(cache)
result=dict(kind='timelearner_windows_count_complete_primary_restoration',schema_version=1,archive=before,bundle=file_record(bundle),restoration=restoration,all_original_member_bytes_verified=True,producer_original_files_unchanged=True,verification_on_separate_tree_on_Windows=True,independent_host_verification=False,disposable_verified_cache_removed=not cache.exists(),seconds=time.monotonic()-start,scientific_verdict=None)
(output/'restoration-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
