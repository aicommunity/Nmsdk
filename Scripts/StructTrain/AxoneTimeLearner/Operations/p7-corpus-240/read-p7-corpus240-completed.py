"""Finite readback of completed corpus checks; no compiler or probe replay."""
import hashlib,json,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SOURCE=CTL/'p7-corpus240-qualification-01/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
import distributed_main_completion as c
out=DATA/'Reviews/p7-corpus240-completed-readback-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_P7_corpus_completed_readback',finished=False,complete=False,models_executed=False,compilation_repeated=False,
    CPP_probe_repeated=False,original_CPP_owner_natural_closure=False,terminated_auxiliary_images='unknown; images not recorded before original refusal',
    Native_attestation_produced=False,P7_native_binding_and_CPP_runtime_integration_accepted=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    owner_path=CTL/'p7-corpus240-qualification-01/result.json';owner=c.read(owner_path)
    assert owner['kind']=='axone_P7_corpus_fidelity_qualification'and owner['finished']is True and owner['complete']is False and owner['source_files_verified']==564
    assert owner['producer_source_commit']=='c3c36147f5dd3bdc859ab1c6178a19167c67193b'and owner['bin_commit']=='2d18851237300183a054e9418bc6919ca309fd81'
    assert [r['stage']for r in owner['stages']]==['source-tests','real-parents','cpp']and [r['naturally_closed']for r in owner['stages']]==[True,True,False]
    assert all(c.natural(r['owned_job'])for r in owner['stages'][:2]);job=owner['stages'][2]['owned_job']
    assert job['job_name']==r'Local\AxoneWorker-5bf18674-9cfe-46f4-b691-217e22504491'and job['process_times']['creation_filetime']=='134409866886376798'
    assert job['execution']=='descendants_remaining'and job['validity']=='valid'and job['returncode']==1 and job['all_processes_closed']is True and job['descendants_terminated']is True
    assert set(job['descendants_at_main_exit'])==set(job['job_pids_after_main_signal'])=={7252,14200}
    tests_path=DATA/'Reviews/p7-corpus240-source-tests-owner-01/source-tests.json';tests=c.read(tests_path)
    assert tests['tests_expected']==tests['tests_run']==200 and tests['failures']==tests['errors']==tests['skipped']==0 and tests['models_executed']is False
    actual_path=DATA/'Reviews/p7-corpus240-real-parents-01/result.json';actual=c.read(actual_path)
    assert actual['finished']is True and actual['complete']is True and len(actual['cases'])==60 and actual['canonical_native_copies']==50 and actual['reformatted_native_copies']==10
    assert all(r['full_decoded_corpus_equal']is True for r in actual['cases'])and actual['models_executed']is False
    cpp_path=DATA/'Reviews/p7-corpus240-cpp-01/result.json';cpp=c.read(cpp_path)
    assert cpp['finished']is True and cpp['complete']is False and cpp['compiler_returncode']==cpp['probe_returncode']==0 and 'unexpected_owned_process_not_terminated'in cpp['error']
    probe_path=cpp_path.parent/'probe.stdout.log';probe=json.loads(probe_path.read_bytes());required={'source_and_native_corpus_have_separate_fingerprints',
        'reformatted_native_corpus_preserves_full_inputs','full_corpus_change_rejected_even_with_same_patterns','native_boolean_not_equal_to_source_number','canonical_source_bytes_remain_exact'}
    assert probe['kind']=='axone_robustness_window_metadata_probe'and probe['checks_passed']==len(probe['checks'])==39 and probe['actual_source_batches_checked']==270
    assert required<=set(probe['checks'])and probe['metadata_fixtures_only']is True and probe['neuron_models_created']==probe['native_window_tests_executed']==0
    assert Path(probe['loaded_qt_core'])==Path(r'C:\Qt\5.15.2\msvc2019_64\bin\Qt5Core.dll')and not(cpp_path.parent/'probe.stderr.log').read_bytes()
    manifest_path=CTL/'p7-corpus240-source-01/source.json';manifest=c.read(manifest_path)
    assert manifest['producer_source_commit']==owner['producer_source_commit']and manifest['bin_commit']==owner['bin_commit']and len(manifest['files'])==564
    names={r['projection_path']for r in manifest['files']};assert {p.relative_to(SOURCE).as_posix()for p in SOURCE.rglob('*')if p.is_file()}==names
    for r in manifest['files']:
        path=SOURCE/r['projection_path'];raw=path.read_bytes()
        assert c.record(path)=={k:r[k]for k in('bytes','sha256')}and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r['git_blob']
    old_profile=c.read(DATA/'Reviews/retained-p7-parent239-cpp-01/result.json')
    for r in [old_profile['compiler_profile'],*old_profile['dependencies']]:assert c.record(Path(r['path']))=={k:r[k]for k in('bytes','sha256')}
    results={name:dict(path=str(path),**c.record(path))for name,path in [('original_owner',owner_path),('tests',tests_path),('actual',actual_path),('CPP_worker_failure',cpp_path),('CPP_stdout',probe_path),('source_manifest',manifest_path)]}
    state.update(complete=True,source_tests_passed=200,actual_parent_corpora=60,CPP_checks_passed=39,CPP_source_batches=270,
        canonical_native_copies=50,reformatted_native_copies=10,original_failures_preserved=True,all_owned_processes_closed_after_auxiliary_termination=True,
        source_producer=owner['producer_source_commit'],source_bin=owner['bin_commit'],results=results,CPP_probe=probe,
        executable_at_readback=dict(path=str(CTL/'p7-corpus240-qualification-01/cpp-artifacts/p7_corpus_probe.exe'),**c.record(CTL/'p7-corpus240-qualification-01/cpp-artifacts/p7_corpus_probe.exe')))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
