"""Read completed source checks; never compile or execute a probe again."""
import hashlib,json,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SOURCE=CTL/'p7-retained-cpp242-qualification-01/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
import distributed_main_completion as c
out=DATA/'Reviews/p7-retained-cpp242-completed-readback-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_retained_P7_CPP_completed_readback',finished=False,complete=False,models_executed=False,
    compilation_repeated=False,CPP_probes_repeated=False,original_CPP_owner_natural_closure=False,
    Native_attestation_produced=False,actual_full_translation_unit_compiled=False,
    P7_full_runtime_and_one_plus_ten_accepted=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    owner_path=CTL/'p7-retained-cpp242-qualification-01/result.json';owner=c.read(owner_path)
    assert owner['finished']is True and owner['complete']is False
    assert [r['stage']for r in owner['stages']]==['source-tests','cpp']
    assert [r['naturally_closed']for r in owner['stages']]==[True,False]
    assert c.natural(owner['stages'][0]['owned_job'])
    job=owner['stages'][1]['owned_job']
    assert job['job_name']==r'Local\AxoneWorker-9b307c97-fd8e-48a1-8b49-6c078d302206'
    assert job['process_times']['creation_filetime']=='134409893327174563'
    assert job['execution']=='descendants_remaining'and job['validity']=='valid'and job['returncode']==1
    assert job['all_processes_closed']is True and job['descendants_terminated']is True
    assert set(job['descendants_at_main_exit'])==set(job['job_pids_after_main_signal'])=={5856,12832}
    tests_path=DATA/'Reviews/p7-retained-cpp242-source-tests-owner-01/source-tests.json';tests=c.read(tests_path)
    assert tests['tests_expected']==tests['tests_run']==242 and tests['failures']==tests['errors']==tests['skipped']==0
    assert tests['models_executed']is False and tests['actual_incomplete_P6_gate_rejected']is True
    cpp_path=DATA/'Reviews/p7-retained-cpp242-01/result.json';cpp=c.read(cpp_path)
    assert cpp['finished']is True and cpp['complete']is False and 'unexpected_owned_process_not_terminated'in cpp['error']
    assert cpp['models_created']==0 and cpp['Native_attestation_produced']is False and cpp['P7_native_binding_admitted']is False
    assert [r['label']for r in cpp['probes']]==['schema1','schema2']
    for row,count,batches in zip(cpp['probes'],(39,64),(270,540)):
        assert row['compiler_returncode']==row['probe_returncode']==0
        probe_path=cpp_path.parent/(row['label']+'-probe.stdout.log');probe=json.loads(probe_path.read_bytes())
        assert probe==row['probe']and probe['checks_passed']==len(probe['checks'])==count
        assert not(cpp_path.parent/(row['label']+'-probe.stderr.log')).read_bytes()
        assert Path(probe['loaded_qt_core'])==Path(r'C:\Qt\5.15.2\msvc2019_64\bin\Qt5Core.dll')
        if row['label']=='schema1':assert probe['actual_source_batches_checked']==batches and probe['neuron_models_created']==probe['native_window_tests_executed']==0
        else:
            assert probe['schema2_batches_checked']==batches and probe['actual_retained_parents']==10
            assert probe['models_created']==0 and probe['P7_native_binding_admitted']is False
            assert probe['global_catalog_fixture_is_source_only']is True
            assert 'actual_unclosed_main_queue_blocks_CPP_admission'in probe['checks']
        rec=row['executable'];assert c.record(Path(rec['path']))==dict(bytes=rec['size'],sha256=rec['sha256'])
    observed=cpp['compiler_auxiliaries_observed'];assert len(observed)==1 and not cpp['compiler_auxiliaries_closed']
    aux=observed[0];assert aux['pid']==5856 and aux['creation_filetime']=='134409893327691901'
    assert aux['job_membership_verified']is True and Path(aux['executable'])==Path(r'C:\Windows\System32\conhost.exe')
    assert aux['image_record']['path']==aux['executable']
    assert c.record(Path(aux['executable']))==dict(bytes=aux['image_record']['size'],sha256=aux['image_record']['sha256'])
    # PID12832 was not queried before refusal. Its image must remain unknown.
    manifest_path=CTL/'p7-retained-cpp242-source-01/source.json';manifest=c.read(manifest_path)
    assert manifest['producer_source_commit']=='5564813cd3f7235e6cf443879d43422ae2a30826'
    assert manifest['bin_commit']=='603474be6eaee7f62a88befbeebb7c683f1eacb8'and len(manifest['files'])==12
    # Reconstruct the complete expected projection, including unchanged files.
    base=CTL/'p7-retained-python241-qualification-01/source'
    expected={p.relative_to(base).as_posix():p.read_bytes()for p in base.rglob('*')if p.is_file()}
    for r in manifest['files']:
        raw=(CTL/'p7-retained-cpp242-source-01'/r['name']).read_bytes()
        assert dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())=={k:r[k]for k in('bytes','sha256')}
        expected[r['projection_path']]=raw.replace(b'\r\n',b'\n')
    actual={p.relative_to(SOURCE).as_posix():p.read_bytes()for p in SOURCE.rglob('*')if p.is_file()}
    assert actual==expected
    prior=c.read(DATA/'Reviews/retained-p7-parent239-cpp-01/result.json')
    for r in [prior['compiler_profile'],*prior['dependencies']]:assert c.record(Path(r['path']))=={k:r[k]for k in('bytes','sha256')}
    state.update(complete=True,Python_tests_passed=242,schema1_CPP_checks=39,schema2_CPP_checks=64,
        schema1_batches_checked=270,schema2_batches_checked=540,actual_retained_parents=10,
        actual_unclosed_main_P6_negative_gate_passed=True,source_files_verified=len(actual),
        original_failures_preserved=True,all_owned_processes_closed_after_auxiliary_termination=True,
        identified_auxiliary=aux,other_terminated_auxiliary=dict(pid=12832,image='unknown'),
        source_producer=manifest['producer_source_commit'],source_bin=manifest['bin_commit'],
        results={key:dict(path=str(path),**c.record(path))for key,path in
            [('original_owner',owner_path),('tests',tests_path),('CPP_worker_failure',cpp_path),('source_manifest',manifest_path)]})
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
