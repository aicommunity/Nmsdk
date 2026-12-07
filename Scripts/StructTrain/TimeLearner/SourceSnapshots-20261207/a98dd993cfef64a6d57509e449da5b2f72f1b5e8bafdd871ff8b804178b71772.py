from pathlib import Path
import datetime,json,os,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/queued-postcheck-correction-dn9';assert not c.exists();c.mkdir()
assert (b/'controls/heldout-report-isolated-dm5/render-exception.json').exists()
assert not (b/'jobs/native-dimension-lifecycle-closure-dn2').exists()
assert not (b/'jobs/classic-policy4-third-pulse-eight-dn7').exists()
rows=[]
for name,pid,created in [('dimension-lifecycle-native-dn2',13180,'134400149169865584'),
                         ('classic-third-pulse-sensitivity-dn7',3468,'134400160390692366')]:
    root=b/'controls'/name;owner=json.loads((root/'owner.json').read_bytes())
    assert owner['pid']==pid and owner['creation_filetime']==created
    assert not list(root.rglob('owned-process.json')) and (root/'waiting.json').exists()
    assert not (root/'prepared.json').exists() and not (root/'declared-inventory.json').exists()
    handle=k.OpenProcess(0x101001,False,pid)
    assert handle,'owned_waiting_process_not_observable'
    try:
        actual=api.identity(handle)
        assert actual['creation_filetime']==created and os.path.samefile(actual['executable'],owner['executable'])
        was_live=api.running(handle)
        if was_live:api.check(api.terminate_process(handle,130));assert api.wait(handle,10000)==0
    finally:api.close(handle)
    assert not live(api,k,owner)
    rows.append(dict(control=name,owner=owner,execution='interrupted',reason='superseded_unstarted_queue_after_report_postcheck_schema_error',
                     native_execution_started=False,owned_process_closed=True,source_control_files_unchanged=True))
r=dict(kind='timelearner_unstarted_queue_correction',schema_version=1,
       observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),queues=rows,
       existing_scientific_native_jobs_touched=False,source_model_unchanged=True,scientific_verdict=None)
(c/'receipt.json').write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(r))
