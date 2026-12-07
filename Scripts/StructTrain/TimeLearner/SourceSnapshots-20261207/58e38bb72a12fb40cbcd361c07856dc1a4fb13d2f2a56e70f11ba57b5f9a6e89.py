from pathlib import Path
import base64,hashlib,json,os,subprocess,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-delay-connected-fixture-native-win-ax3';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
try:
 api,k=_kernel();c=b/'controls/windows-delay-fixture-closed-audit-native18-queue-ax40';old=b/'controls/windows-delay-closed-audit-native132-queue-av26';t=json.loads((c/'terminal.json').read_bytes());assert t['native_checks_passed']and t['JUnit']['observed']==18
 assert not live(api,k,json.loads((c/'owner.json').read_bytes()))and task('TimeLearnerQueue-delay-fixture-native18-ax40')['instances']==0
 op=b/'archive-transfers/Delay-complete-proof-ax42';assert not op.exists();op.mkdir(parents=True);sources={}
 roots={'previous-controls':old,'fixed-controls':c,'previous-native132':b/'jobs/windows-delay-candidate-native132-av26','previous-artifact-audit':b/'jobs/windows-delay-candidate-closed-build-audit-av26','fixed-native18':b/'jobs/windows-delay-fixture-native18-ax40','fixed-artifact-audit':b/'jobs/windows-delay-fixture-closed-build-audit-ax40','fixed-build-metadata':b/'jobs/windows-delay-connected-fixture-native-sdk-build-ax3'}
 for role,root in roots.items():
  assert root.is_dir()
  for folder,children,names in os.walk(root,followlinks=False):
   children[:]=[n for n in children if n!='.git']
   for name in names:
    p=Path(folder)/name;assert p.is_file()and not p.is_symlink()and not p.is_junction();sources[role+'/'+p.relative_to(root).as_posix()]=p
 for role,root in [('previous-controls',old),('fixed-controls',c)]:
  p=op/(role+'-final.bundle');subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(root),'bundle','create',str(p),'--all'],capture_output=True,timeout=60,check=True,creationflags=subprocess.CREATE_NO_WINDOW);sources[role+'/final-history.bundle']=p
 sources['publication/producer.py']=Path(__file__)
 assert sum(p.stat().st_size for p in sources.values())<64*1024**2
 bundle=create_native_bundle(sources,op/'package',dictionary_bytes=16*1024**2,deduplicate_content=True)
 result=dict(kind='timelearner_Windows_complete_Delay_native_proof_export',schema_version=1,members=len(sources),expanded_bytes=bundle['expanded_bytes'],current_control_histories_included=True,previous132_preserved=True,new18_preserved=True,scientific_verdict=None,files={})
 for leaf in('primary.tar.xz','bundle.json'):
  raw=(op/'package'/leaf).read_bytes();assert len(raw)<16*1024**2;result['files'][leaf]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
 (op/'export-metadata.json').write_text(json.dumps({k:v for k,v in result.items()if k!='files'},indent=2)+'\n');print(json.dumps(result,allow_nan=False))
except BaseException as e:print(json.dumps(dict(exported=False,reason=str(e),traceback=traceback.format_exc())))
