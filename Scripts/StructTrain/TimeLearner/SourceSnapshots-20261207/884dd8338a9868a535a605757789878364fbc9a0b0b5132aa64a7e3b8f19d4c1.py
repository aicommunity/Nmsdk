from pathlib import Path
import os,sys,json,subprocess,io,unittest,hashlib,traceback,shutil
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());actor=Path(q['source']);sys.path.insert(0,str(actor));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));before=_source_snapshot(actor,q['source_commit']);write(out/'source-before.json',before);stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_windows_full_name_gate');result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(out/'tests.log').write_bytes(stream.getvalue().encode());summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped));write(out/'tests.json',summary);assert result.testsRun==8 and result.wasSuccessful()and not result.skipped
 assert _source_snapshot(actor,q['source_commit'])==before;write(out/'source-after.json',before);handle=k.OpenProcess(1053712,False,os.getpid());assert handle
 try:loaded=[file_record(p)for p in api.modules(handle)]
 finally:k.CloseHandle(handle)
 write(out/'loaded-files.json',loaded);files={p.name:p for p in out.iterdir()if p.is_file()and p.name!='worker.log'}
 for row in loaded:files['loaded-bytes/'+row['sha256']]=Path(row['path'])
 for name in ['.gitattributes','worker.py','request.json','dispatch.ps1','source-patterns.txt']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);files['controls.bundle']=bundle;packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert json.loads((nas/'archive.root.json').read_bytes())['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';cat=dict(kind='Windows8_native_gate_loader_and_full_names_checks',schema_version=1,members=len(packed['members']),objects={name:store(out/'evidence'/name,nas)for name in ['bundle.json','primary.tar.xz']},tests=summary,source_commit=q['source_commit'],source_before_after_equal=True,actual_loaded_bytes_preserved=True,new_Cpp_build=False,new_Train=False,new_model_calculation=False,actual_native_gate_PATH_validation_pending=True,scientific_verdict=None);p=nas/'experiments/2026-11-28/Windows8-native-gate-loader-tests-fr736.json';assert not p.exists();raw=(json.dumps(cat,indent=2)+'\n').encode();p.write_bytes(raw);assert p.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),tests=summary))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
