"""Finite readback of completed metadata outputs; preserve the failed owner."""
import json,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(CTL/'retained-p7-parent239-source-01'),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)]
import distributed_main_completion as c
out=DATA/'Reviews/retained-p7-parent239-cpp-review-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_retained_p7_cpp_completed_metadata_readback',finished=False,complete=False,models_executed=False,
    compilation_repeated=False,CPP_probe_repeated=False,original_owner_natural_closure=False,Native_attestation_produced=False,P7_native_binding_admitted=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    owner_path=CTL/'retained-p7-parent239-cpp-qualification-01/result.json';worker_path=DATA/'Reviews/retained-p7-parent239-cpp-01/result.json'
    before=[c.record(p)for p in(owner_path,worker_path)];owner=c.read(owner_path);worker=c.read(worker_path);job=owner['owned_job']
    assert owner['kind']=='axone_retained_p7_parent_cpp_qualification'and owner['finished']is True and owner['complete']is False and 'assert c.natural(job)'in owner['error']
    assert job['kind']=='axone_windows_owned_worker_result'and job['ownership_scope']=='bound_windows_worker_job'and job['job_name']==r'Local\AxoneWorker-74e233b5-334c-45f8-87f1-972f52115f39'
    assert job['execution']=='descendants_remaining'and job['reason']=='descendants_remaining'and job['validity']=='valid'and type(job['returncode'])is int and job['returncode']==0
    assert job['all_processes_closed']is True and job['descendants_terminated']is True and job['loaded_native_files_captured_by_this_wrapper']is False
    assert set(job['descendants_at_main_exit'])==set(job['job_pids_after_main_signal'])=={1032,10184}and job['process_times']['creation_filetime']=='134409847206790094'
    assert worker['kind']=='axone_retained_p7_parent_cpp_metadata_worker'and worker['finished']is True and worker['complete']is True and worker['compiler_returncode']==0 and worker['probe_returncode']==0
    assert worker['models_created']==0 and worker['P7_native_binding_admitted']is False and worker['checks_passed']==26 and worker['actual_retained_parents']==10
    logs=worker_path.parent;probe=json.loads((logs/'probe.stdout.log').read_bytes());assert probe==worker['probe']and not(logs/'probe.stderr.log').read_bytes()
    expected={'actual_parent_'+name for name in c.universe()[:10]}|{'original_native_not_promoted','composite_native_not_promoted','new_tail_capture_required',
        'diagnostic_classifier_not_promoted','changed_trace_digest_rejected','changed_observation_digest_rejected','changed_physical_digest_rejected',
        'changed_prefix_chronology_rejected','missing_tail_window_rejected','different_original_train_rejected','changed_postcal_graph_rejected',
        'different_frequency_rejected','schema2_shape_is_not_catalog_admission','original_not_renamed_to_tail','global_original_attestation_not_promoted','original_pointer_stays_failed'}
    assert probe['kind']=='axone_retained_p7_parent_metadata_probe'and probe['checks_passed']==26 and len(probe['checks'])==26 and set(probe['checks'])==expected
    assert probe['models_created']==0 and probe['P7_native_binding_admitted']is False and probe['global_catalog_fixture_is_source_only']is True
    manifest_path=CTL/'retained-p7-parent239-cpp-source-01/source.json';manifest=c.read(manifest_path)
    assert manifest['producer_source_commit']=='b9f6d95e16fc0b0a0cadbf23fd4fff3d0e497e90'and manifest['bin_commit']=='40d4e2a428b9f4a9bab31a1eebb115084abc9739'
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    for r in manifest['files']:
        original=manifest_path.parent/r['name'];copied=CTL/'retained-p7-parent239-cpp-qualification-01/source'/r['workspace_path']
        assert c.record(original)==c.record(copied)=={k:r[k]for k in('bytes','sha256')}
        raw=subprocess.check_output([git,'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner','show',manifest['producer_source_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert raw==original.read_bytes().replace(b'\r\n',b'\n')
    for r in [worker['compiler_profile'],worker['executable'],*worker['dependencies']]:assert c.record(Path(r['path']))=={k:r[k]for k in('bytes','sha256')}
    assert Path(probe['loaded_qt_core'])==Path(r'C:\Qt\5.15.2\msvc2019_64\bin\Qt5Core.dll')
    prior=c.read(CTL/'retained-p7-parent239-source-qualification-01/result.json')
    assert prior['complete']is True and prior['tests_passed']==58 and prior['actual_retained_parents']==10
    assert before==[c.record(p)for p in(owner_path,worker_path)]
    state.update(complete=True,metadata_reader_accepted=True,checks_passed=26,actual_retained_parents=10,
        original_owner_failure_preserved=True,all_owned_processes_closed_after_auxiliary_termination=True,
        source_producer=manifest['producer_source_commit'],source_bin=manifest['bin_commit'],
        original_owner=dict(path=str(owner_path),**before[0]),completed_worker=dict(path=str(worker_path),**before[1]),
        source_manifest=dict(path=str(manifest_path),**c.record(manifest_path)),probe=probe)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
