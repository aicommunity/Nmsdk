"""Server-only old/new physical-reader regression on actual accepted562 train0."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
HERE=C/'p8-physical638-tests-01'
OUT=HERE/'run-01'
sys.path[:0]=[str(HERE),str(C),str(C/'p8-peer630-source-01'),str(SDK)]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def read(path):return json.loads(Path(path).read_bytes())


def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def need(value,reason):
    if not value:raise ValueError('p8_physical638_'+reason)


def natural(value):
    return value['returncode']==0 and value['execution']=='completed' and value['validity']=='valid' and value['all_processes_closed'] is True and value['descendants_terminated'] is False


def worker():
    for row in read(HERE/'source-files.json')['files']:
        raw=(HERE/row['name']).read_bytes();need(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],'source_bytes');ast.parse(raw)
    policy=read(HERE/'protocol.json')
    previous=C/'p8-physical636-tests-01/run-01'
    closed=read(previous/'owner.json')
    need(closed==read(previous/'owned-job/result.json') and closed['returncode']==1 and
        closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and
        closed['process_times']['creation_filetime']=='134414886862489259' and
        closed['process_times']['exit_filetime']=='134414886864539537' and
        b'FileNotFoundError' in (previous/'owned-job/stderr.log').read_bytes() and
        not (D/'Reviews/p8-interleaved-physical636-regression-01').exists() and
        not (previous/'actual-numeric-regression.json').exists(),'closed636_pre_numeric_missing_Git_failure')
    failed637=C/'p8-physical637-tests-01/run-01'
    owner637=read(failed637/'owner.json')
    need(owner637==read(failed637/'owned-job/result.json') and owner637['returncode']==1 and
        owner637['all_processes_closed'] is True and owner637['descendants_terminated'] is False and
        owner637['process_times']['creation_filetime']=='134414887871723464' and
        owner637['process_times']['exit_filetime']=='134414887873510825' and
        b'UnicodeDecodeError' in (failed637/'owned-job/stderr.log').read_bytes() and
        not (D/'Reviews/p8-interleaved-physical637-regression-01').exists(),'closed637_pre_numeric_log_encoding_failure')
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    need(git.is_file(),'declared_installed_Git')
    os.environ.update(PATH=str(git.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
    need(record(C/'p8-peer630-source-01/p8_cohort_independent_reading.py')==policy['qualified_context_loader'],
        'qualified_context_loader_source')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    before_sdk=source_closure(SDK)
    context=C/'p8-reader607-context-frozen-01'
    need(record(context/'verification.json')==policy['context_proof'] and record(context/'owner.json')==policy['context_owner'] and
        read(context/'verification.json')['complete'] is True and natural(read(context/'owner.json')),'actual_closed_frozen_context')
    import p8_cohort_independent_reading as common
    old=common.load_reader_context(context/'modules',read(context/'verification.json')['records'])
    new=load('p8_scientific_parent_reading',HERE/'p8_scientific_parent_reading.py')
    sys.path.insert(0,str(HERE))
    accepted=D/'Reviews/p8-whole-span200-TrainCal564-reading-01'
    need(record(accepted/'verification.json')==policy['accepted564_proof'] and
        read(accepted/'verification.json')['complete'] is True and
        read(accepted/'verification.json')['whole_TrainCal_semantics_read'] is True and natural(read(accepted/'owner.json')),
        'accepted_real200_parent')
    primary=D/'NativeChecks/p8-traincal562-n15-span200-r01-cohost-01'
    condition=read(primary/'inputs/runtime-case.json')
    study=new.Study(primary/'native-gate/native/P8ScientificTrainCal')
    initial=study.json('initial-fingerprints.json');value=study.json('train0.json')
    before=dict(proof=record(accepted/'verification.json'),condition=record(primary/'inputs/runtime-case.json'))
    checks=[];streams=[]
    regression_root=D/'Reviews/p8-interleaved-physical638-regression-01'
    regression_root.mkdir(exist_ok=False)
    for name,module in [('old607',old),('new636',new)]:
        target=regression_root/name;target.mkdir(exist_ok=False)
        stream=module.ManagedTrainStream(condition,initial,target);checked=stream.consume(study.root,value)
        checks.append(checked);streams.append(stream)
    a,b=streams
    need(checks[0]==checks[1] and a.captures==b.captures and a.first_receiver==b.first_receiver and
        a.tree.previous==b.tree.previous and a.tree.latest==b.tree.latest and a.sequence==b.sequence and
        a.terminal_packets==b.terminal_packets and a.scalars==b.scalars==450015,'actual_all_numeric_and_structural_results_unchanged')
    need(before==dict(proof=record(accepted/'verification.json'),condition=record(primary/'inputs/runtime-case.json')),'accepted_metadata_unchanged')
    need(source_closure(SDK)==before_sdk,'frozen_SDK_unchanged')
    regression=dict(complete=True,actual_original_attempt=primary.name,window='train0',dense_scalars=450015,
        samples=30001,old_and_new_physical_results_equal=True,Native_replayed=False,
        new_interleaved_native_data_attested=False,whole_TrainCal_accepted=False)
    (OUT/'actual-numeric-regression.json').write_text(json.dumps(regression,indent=2),encoding='utf-8')
    suite=unittest.defaultTestLoader.loadTestsFromNames(['test_p8_interleaved_schedule_reading','test_p8_interleaved_training_reading'])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    proof=dict(complete=result.wasSuccessful(),tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        actual_original_dense_regression=regression,models_executed=False,new_reservations_created=False,
        whole_archive_scientific_acceptance=False,source_AST_checked=True)
    (OUT/'verification.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':
    if sys.argv[1:]==['--worker']:raise SystemExit(worker())
    OUT.mkdir(exist_ok=False)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    import bounded_windows_job_membership as bounded
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=OUT/'owned-job',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as job:
        bounded.install(job);closed=job.wait()
    (OUT/'owner.json').write_text(json.dumps(closed,indent=2),encoding='utf-8')
    raise SystemExit(0 if natural(closed) else 1)
