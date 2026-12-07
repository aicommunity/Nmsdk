from pathlib import Path
import hashlib,importlib.util,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
try:
    source=b/'controls/windows-process-lifetime-ab-dn16';p=source/'candidate.py'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
    name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,p);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    terminal=json.loads((source/'terminal.json').read_bytes());assert terminal['results']['after']['checks']==dict(testsRun=5,failures=0,errors=0,skipped=0,successful=True)
    assert terminal['results']['before']['checks']['errors']==2
    api,k=module._kernel();assert all(not module.live(api,k,json.loads(p.read_bytes()))for p in source.rglob('owned-process.json'))
    c=b/'controls/windows-process-lifetime-AB-archive-dn24';assert not c.exists();c.mkdir()
    files={}
    for p in source.rglob('*'):
        if '.git' in p.relative_to(source).parts:continue
        assert not p.is_symlink()and not p.is_junction()
        if p.is_file():files[p.relative_to(source).as_posix()]=p
    package=create_native_bundle(files,c/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
    record=dict(kind='timelearner_real_process_lifetime_AB_closed_archive',schema_version=1,
        primary=file_record(c/'package/primary.tar.xz'),bundle=file_record(c/'package/bundle.json'),
        members=len(files),expanded_bytes=package['expanded_bytes'],before_checks=terminal['results']['before']['checks'],
        after_checks=terminal['results']['after']['checks'],source_root=terminal['source_root'],
        all_test_processes_closed=True,native_neuron_execution=False,scientific_verdict=None)
    (c/'terminal.json').write_bytes((json.dumps(record,indent=2)+'\n').encode());print(json.dumps(record))
except BaseException as error:print(json.dumps(dict(operation_error=str(error),traceback=traceback.format_exc())))
