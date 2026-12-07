from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-delay-connected-fixture-native-win-ax3';op=b/'archive-transfers/Delay-complete-proof-ax44';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
try:
 roots={'previous-controls':b/'controls/windows-delay-closed-audit-native132-queue-av26','fixed-controls':b/'controls/windows-delay-fixture-closed-audit-native18-queue-ax40','previous-native132':b/'jobs/windows-delay-candidate-native132-av26','previous-artifact-audit':b/'jobs/windows-delay-candidate-closed-build-audit-av26','fixed-native18':b/'jobs/windows-delay-fixture-native18-ax40','fixed-artifact-audit':b/'jobs/windows-delay-fixture-closed-build-audit-ax40','fixed-build-metadata':b/'jobs/windows-delay-connected-fixture-native-sdk-build-ax3','previous-build-metadata':b/'jobs/windows-delay-candidate-native-sdk-build-av3'}
 sources={}
 for role,root in roots.items():
  assert root.is_dir()
  for folder,children,names in os.walk(root,followlinks=False):
   children[:]=[n for n in children if n!='.git']
   for name in names:
    p=Path(folder)/name;assert p.is_file()and not p.is_symlink()and not p.is_junction();sources[role+'/'+p.relative_to(root).as_posix()]=p
 for role in('previous-controls','fixed-controls'):
  p=op/(role+'-final.bundle');subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(roots[role]),'bundle','create',str(p),'--all'],capture_output=True,timeout=60,check=True,creationflags=subprocess.CREATE_NO_WINDOW);sources[role+'/final-history.bundle']=p
 sources['publication/worker.py']=op/'archive-worker.py';sources['publication/controls.bundle']=op/'controls.bundle'
 size=sum(p.stat().st_size for p in sources.values());assert size<4*1024**3
 (op/'progress.json').write_text(json.dumps(dict(stage='compressing_all_primary_including132_native_data',members=len(sources),expanded_input_bytes=size))+'\n')
 bundle=create_native_bundle(sources,op/'package',dictionary_bytes=16*1024**2,deduplicate_content=True)
 result=dict(kind='timelearner_complete_Windows_Delay_proof_archive',schema_version=1,members=len(sources),expanded_bytes=bundle['expanded_bytes'],archive_bytes=bundle['archive_bytes'],archive=file_record(op/'package/primary.tar.xz'),bundle=file_record(op/'package/bundle.json'),previous132_and_fixed18_primary_preserved=True,current_control_histories_included=True,independent_restoration_pending=True,scientific_verdict=None)
 (op/'archive-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
except BaseException as e:
 (op/'archive-exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc()),indent=2)+'\n');raise
