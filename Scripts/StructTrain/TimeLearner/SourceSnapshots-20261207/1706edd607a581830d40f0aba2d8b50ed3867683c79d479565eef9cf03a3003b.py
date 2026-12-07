from pathlib import Path
import hashlib,importlib.util,json,os,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,p);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
api,k=module._kernel();rows=[]
assert not (b/'jobs/native-dimension-lifecycle-closure-dn2').exists()and not (b/'jobs/classic-policy4-third-pulse-eight-dn7').exists()
for name,pid,created in [('dimension-lifecycle-native-dn2',13180,'134400149169865584'),('classic-third-pulse-sensitivity-dn7',3468,'134400160390692366')]:
    root=b/'controls'/name;owner=json.loads((root/'owner.json').read_bytes())
    assert owner['pid']==pid and owner['creation_filetime']==created
    assert not list(root.rglob('owned-process.json')) and not (root/'prepared.json').exists()and not(root/'declared-inventory.json').exists()
    was_live=module.live(api,k,owner)
    if was_live:
        handle=k.OpenProcess(0x101001,False,pid);assert handle
        try:
            actual=api.identity(handle);assert actual['creation_filetime']==created and os.path.samefile(actual['executable'],owner['executable'])
            if api.running(handle):api.check(api.terminate_process(handle,130));assert api.wait(handle,10000)==0
        finally:api.close(handle)
    assert not module.live(api,k,owner)
    rows.append(dict(control=name,owner=owner,was_live=was_live,owned_process_closed=True,
                     execution='interrupted',native_execution_started=False,reason='superseded_unstarted_dependency_after_report_postcheck_failure'))
c=b/'controls/queued-postcheck-correction-dn17';assert not c.exists();c.mkdir()
r=dict(kind='timelearner_unstarted_queues_interruption_confirmed',schema_version=1,
       observer_source_root='52cb5019f2e9b5ef3e0333e6fd70f530d2fa69fd',real_lifetime_tests_passed=5,
       queues=rows,existing_neural_jobs_touched=False,scientific_verdict=None)
(c/'receipt.json').write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(r))
