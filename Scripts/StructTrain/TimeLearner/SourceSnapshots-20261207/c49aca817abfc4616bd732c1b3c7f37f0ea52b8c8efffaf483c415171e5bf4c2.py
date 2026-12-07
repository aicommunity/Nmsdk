from pathlib import Path
import datetime,hashlib,importlib.util,json,os,sys,time,traceback,unittest
c=Path(sys.argv[1]);request=json.loads((c/'request.json').read_bytes());source=Path(request['sdk_source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
lease=registry=None;started=time.monotonic()
def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    if os.name=='nt':
        from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
        api,k=_kernel();owner=dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess()))
    else:
        from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
        from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
        import resource
        resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,4*1024**3))
        owner=_identity();base=Path('/media/user/Data/TimeLearnerRefactor');registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
        lease=registry.reserve(c.name,[dict(path=str(source),access='read'),dict(path=str(Path(request['model']).parent),access='read'),dict(path=str(c),access='write')],ttl_seconds=1800,demands=dict(slots=0,memory_bytes=4*1024**3,disk_bytes=64*1024**2))
        write(c/'reservation.json',lease)
    write(c/'owner.json',owner)
    modules=[]
    for row in request['modules']:
        path=c/row['path'];assert file_record(path)['sha256']==row['sha256']
        assert row['module']not in sys.modules,'never_replace_an_existing_SDK_module'
        spec=importlib.util.spec_from_file_location(row['module'],path);module=importlib.util.module_from_spec(spec);sys.modules[row['module']]=module;spec.loader.exec_module(module);modules.append(module)
    model_path=Path(request['model']);before=file_record(model_path);os.environ['TIMELEARNER_ACTUAL_DATA3_MODEL']=str(model_path)
    suite=unittest.TestLoader().loadTestsFromModule(modules[1])
    with(c/'tests.log').open('x',encoding='utf-8')as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    checks=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful());write(c/'test-result.json',checks)
    assert result.testsRun==5 and result.wasSuccessful()and not result.skipped,'actual_DATA3_representation_checks_failed'
    descriptor=modules[0].describe_candidate_representation(json.loads(model_path.read_bytes()));write(c/'descriptor.json',descriptor)
    assert file_record(model_path)==before
    write(c/'terminal.json',dict(execution='completed',validity='valid',tests=checks,descriptor=descriptor,model_file=before,source_root=request['source_root'],production_modules=request['modules'],actual_source_unchanged=True,native_job_started=False,scientific_verdict=None,wall_seconds=time.monotonic()-started,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
    write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),native_job_started=False,scientific_verdict=None));raise
finally:
    if lease is not None:registry.release(lease['token'],note='Actual DATA3 representation metadata tests closed; no native calculation started')
