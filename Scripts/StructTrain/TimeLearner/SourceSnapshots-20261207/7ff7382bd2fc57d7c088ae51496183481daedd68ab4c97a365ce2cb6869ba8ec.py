from pathlib import Path
import os, sys, json, subprocess, copy, traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
base=Path('C:/Projects/TimeLearnerWorker');tools=base/'source-cross-platform-recognition-images-a2';sys.path.insert(0,str(tools))
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
out=base/'jobs/windows-recognition-image-portability11-a2';controls=base/'controls/recognition-image-portability11-a2'
if len(sys.argv)>1 and sys.argv[1]=='tests':
    import unittest
    fixture=base/'jobs/windows-elder-recognition-images-diff-a2';before={p.name:file_record(p) for p in fixture.glob('*definitions.json')}
    assert len(before)==2
    suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_recognition_image_portability')
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    after={p.name:file_record(p) for p in fixture.glob('*definitions.json')};assert before==after
    value={'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),'fixture_before':before,'fixture_after':after}
    write(out/'tests.json',value)
    assert result.testsRun==11 and result.wasSuccessful() and not result.skipped,value
    sys.exit(0)
assert not out.exists() and not controls.exists();out.mkdir();controls.mkdir();(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
os.environ['TIMELEARNER_RECOGNITION_IMAGE_PORTABILITY_DIR']=str(base/'jobs/windows-elder-recognition-images-diff-a2')
closure=source_closure(tools);assert closure['root']['head']=='72071842c9abcb65d9e177d92c675106ef4e41dd'
import Scripts.StructTrain.TimeLearner.windows_process as backend
manifest=copy.deepcopy(load(base/'controls/elder-single-sweep-baseline8-a1/python-runtime.json'))
manifest['windows_source_root']=str(tools);manifest['source_closure']=closure;manifest['windows_backend']=file_record(Path(backend.__file__))
manifest['build_flags']['windows_backend_sha256']=manifest['windows_backend']['sha256'];manifest['build_flags']['role']='actual_cross_platform_storage11_regression'
write(controls/'scope.json',{'suite':'RecognitionImagePortabilityTest','count':11,'memory_bytes':2*1024**3,'tasks':32,'wall_seconds':900,'scientific_verdict':None})
manifest['app_ini']=file_record(controls/'scope.json');manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
write(controls/'python-runtime.json',manifest);(controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n')
def git(*args):return subprocess.check_output(['git','-C',str(controls),*args],creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.PIPE).decode().strip()
git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('config','core.autocrlf','false');git('add','-f','.');git('commit','-qm','Declare eleven actual cross-platform storage image regressions')
write(out/'controls.json',{'commit':git('rev-parse','HEAD'),'directory':str(controls)})
passed=False
try:
    for key,value in manifest['loader_environment'].items():
        if value is None:os.environ.pop(key,None)
        else:os.environ[key]=value
    result=execute(manifest,['-B','-X','utf8',str(controls/'producer.py'),'tests'],tools,out/'process',memory_bytes=2*1024**3,maximum_processes=32,maximum_wall_seconds=900,lock_file=base/'locks/worker.lock',cooperative_capture=False)
    write(out/'process-result.json',result)
    assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],result
    assert source_closure(tools)==closure
    passed=True
except Exception as error:
    write(out/'exception.json',{'reason':type(error).__name__+': '+str(error),'traceback':traceback.format_exc()});raise
finally:write(out/'terminal.json',{'regressions_passed':passed,'scientific_verdict':None,'whole_plan_complete':False})
print(json.dumps({'passed':passed,'controls':git('rev-parse','HEAD'),'tests':load(out/'tests.json'),'process':result}))
