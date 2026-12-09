"""Qualify NEW request mapping on the actual400 published declarations only.

No old source suites, configuration regeneration, compiler or native execution.
Freeze fixtures are metadata expectations, never trained/scientific models.
"""
import ast
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'evaluation-request443-source-01'
OWNER = C/'evaluation-request443-owner-01'
OUT = D/'Reviews/evaluation-request443-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec);sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name'];assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes(),filename=str(path))
    assert Path(__file__).read_bytes() == git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p = read(OWN/'protocol.json')
    assert p['kind'] == 'axone_P8_native_evaluation_request_source_qualification' and p['schema_version'] == 1
    assert p['expected_tests'] == 10 and p['expected_panels'] == 400 and p['expected_phase_requests'] == 1920
    assert p['models_allowed'] is p['compiler_allowed'] is p['runtime_execution_allowed'] is False
    assert p['limits'] == dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800)
    for name in ('p8_common_input_panels.py','p8_independent_evaluation.py'):
        assert (OWN/name).read_bytes() == git(GIT,CACHE,'show',p['retained_source_root']+':Scripts/StructTrain/AxoneTimeLearner/'+name)
    return own,p


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,compiler_executed=False,native_repeated=False,
        old_source_suites_repeated=False,old_configuration_sets_regenerated=False,
        real_model_freeze_or_Cal_attested=False,full_P8_accepted=False)
    try:
        before = source_closure(SDK);own,p = declaration()
        panels = load('p8_common_input_panels',OWN/'p8_common_input_panels.py')
        evaluation = load('p8_independent_evaluation',OWN/'p8_independent_evaluation.py')
        load('p8_native_evaluation_request',OWN/'p8_native_evaluation_request.py')
        tests = load('test_p8_native_evaluation_request',OWN/'test_p8_native_evaluation_request.py')
        scope = OUT/'inputs';(scope/'Bin').mkdir(parents=True)
        panel_index_raw = git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+panels.PANEL_BASE+'index.json')
        evaluation_index_raw = git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+evaluation.BASE+'index.json')
        panel_index,evaluation_index = json.loads(panel_index_raw),json.loads(evaluation_index_raw)
        assert panel_index['panel_count'] == evaluation_index['panel_count'] == 400
        assert panels.raw_record(panel_index_raw) == p['panel_index_record']
        assert panels.raw_record(evaluation_index_raw) == p['evaluation_index_record']
        expected = {panels.PANEL_BASE+panels.identifier(s,n,policy,offset)+'.json'
            for s in panels.SPANS for n in panels.RECIPIENTS for policy in panels.POLICIES for offset in range(8)}
        panel_rows = {r['workspace_path']:r for r in panel_index['panels']}
        evaluation_rows = {r['workspace_path']:r for r in evaluation_index['declarations']}
        assert len(panel_rows) == len(evaluation_rows) == 400 and set(panel_rows) == expected
        assert set(evaluation_rows) == {evaluation.BASE+Path(name).name.replace('p8_inputs_','p8_eval_') for name in expected}
        paths = [*[panels.corpus_path(s) for s in panels.SPANS],*sorted(panel_rows),*sorted(evaluation_rows),
            panels.PANEL_BASE+'index.json',evaluation.BASE+'index.json']
        assert len(paths) == len(set(paths)) == 807
        inventory,total = {},0
        for path in paths:
            assert path.startswith(('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/',panels.PANEL_BASE,evaluation.BASE))
            assert not Path(path).is_absolute() and '..' not in Path(path).parts
            raw = git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+path)
            assert 0 < len(raw) <= 1024**2
            ref = panels.raw_record(raw)
            if path in panel_rows:assert ref == {k:panel_rows[path][k] for k in ('bytes','sha256')}
            if path in evaluation_rows:assert ref == {k:evaluation_rows[path][k] for k in ('bytes','sha256')}
            target = scope/'Bin'/path;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(raw)
            inventory[path] = ref;total += len(raw);assert total <= 128*1024**2
        save(OUT/'input-inventory.json',inventory)
        os.environ['AXONE_READER_SOURCE_ROOT'] = str(scope)
        with (OUT/'new-source-tests.log').open('x',encoding='utf-8') as stream:
            checked = unittest.TextTestRunner(stream=stream,verbosity=2).run(
                unittest.defaultTestLoader.loadTestsFromTestCase(tests.NativeEvaluationRequestTests))
        state['source_tests'] = dict(tests_run=checked.testsRun,failures=len(checked.failures),errors=len(checked.errors),skipped=len(checked.skipped))
        assert state['source_tests'] == dict(tests_run=10,failures=0,errors=0,skipped=0)
        assert tests.NativeEvaluationRequestTests.all_panels_tested == 400 and tests.NativeEvaluationRequestTests.phase_requests_tested == 1920
        assert all(record(scope/'Bin'/name) == ref for name,ref in inventory.items())
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],input_bin_commit=own['bin_commit'],
            all_panels_tested=400,phase_requests_tested=1920,input_files=807,input_bytes=total,
            unique_cold_ordinals_verified=True,unchanged_inputs_rechecked=True,base_sdk_unchanged=True,
            cpp_decoder_execution_verified_by_this_job=False,scientific_case_and_real_freeze_still_required=True,
            input_inventory=dict(path=str(OUT/'input-inventory.json'),**record(OUT/'input-inventory.json')))
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state = dict(complete=False,finished=False,models_executed=False,full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'evaluation-request443-job-01',**read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
