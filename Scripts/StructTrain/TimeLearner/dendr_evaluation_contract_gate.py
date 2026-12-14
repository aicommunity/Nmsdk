"""Run the finite evaluation-rule regressions on .12 without model calls."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest


def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2);stream.write('\n')


def run(controls):
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    selection=q['schema_version']==3
    locking=q['schema_version']==4
    base=Path('/home/user/dendr-timelearner2')
    host=Path('/home/user/Nmsdk-experiments') if selection or locking else Path('/home/user/timelearner-refactor')
    matrix=q['schema_version']==2
    assert q['schema_version'] in (1,2,3,4) and q['kind']==('dendr_timelearner2_Test_lock_contract_gate' if locking else
        'dendr_timelearner2_variant_selection_contract_gate' if selection else
        'dendr_timelearner2_matrix_contract_gate' if matrix else 'dendr_timelearner2_evaluation_contract_gate')
    if selection or locking:assert q['worker_host']=='Worker4'
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    context=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['storage_id'],'primary');primary=context.checked()
    before=source_closure(sdk);output=base/'readbacks'/q['job_id'];assert not output.exists();output.mkdir()
    registry=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    try:
        lease=registry.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(output,'write'))],ttl_seconds=600,
            demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
        published=primary/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in
            (primary/'objects',published)],ttl_seconds=600,demands=dict(disk_bytes=64*1024**2))
        write(output/'reservations.json',dict(worker=lease,primary=disk))
        for filename,sha in q['files'].items():assert hashlib.sha256((controls/filename).read_bytes()).hexdigest()==sha
        def module(filename,name):
            spec=importlib.util.spec_from_file_location(name,controls/filename);m=importlib.util.module_from_spec(spec)
            sys.modules[name]=m;spec.loader.exec_module(m);return m
        name='dendr_evaluation_lock' if locking else 'dendr_variant_selection' if selection else 'dendr_condition_requests' if matrix else 'dendr_evaluation'
        if matrix or selection or locking:
            module('dendr_frequency.py','Scripts.StructTrain.TimeLearner.dendr_frequency')
        if selection or locking:
            module('dendr_condition_requests.py','Scripts.StructTrain.TimeLearner.dendr_condition_requests')
        if locking:
            module('dendr_evaluation.py','Scripts.StructTrain.TimeLearner.dendr_evaluation')
            module('dendr_variant_selection.py','Scripts.StructTrain.TimeLearner.dendr_variant_selection')
        module(name+'.py','Scripts.StructTrain.TimeLearner.'+name)
        tests=module('test_dendr_evaluation_lock.py' if locking else 'test_dendr_variant_selection.py' if selection else
            'test_dendr_condition_requests.py' if matrix else 'test_dendr_evaluation.py','dendr_actual_contract_tests')
        corpus=sdk/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/measured-corpus-v1'
        for name,sha in q['corpus_files'].items():assert hashlib.sha256((corpus/name).read_bytes()).hexdigest()==sha
        os.environ['TIMELEARNER_DENDR2_CORPUS_ROOT']=str(corpus)
        os.environ['TIMELEARNER_DENDR2_SDK']=str(sdk)
        os.environ['TIMELEARNER_DENDR2_PRIMARY_ROOT']=str(primary)
        os.environ['TIMELEARNER_DENDR2_PROFILE_ROOT']=str(controls/'profiles')
        with (output/'tests.txt').open('x') as stream:
            tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        expected_tests=10 if selection or locking else 5 if matrix else 7
        assert tested.testsRun==expected_tests and tested.wasSuccessful() and not tested.skipped
        assert source_closure(sdk)==before
        result=dict(kind='dendr_timelearner2_Test_lock_contract_admission' if locking else
            'dendr_timelearner2_variant_selection_contract_admission' if selection else
            'dendr_timelearner2_matrix_contract_admission' if matrix else
            'dendr_timelearner2_evaluation_contract_admission',schema_version=1,
            execution='completed',validity='valid',tests=expected_tests,failures=0,errors=0,skipped=0,
            actual_pinned_corpora=10,maximum_physical_windows_per_frequency_instance=317,
            synthetic_threshold_fault_cases=not matrix and not selection and not locking,
            synthetic_variant_decision_fault_cases=selection,real_native_evaluation_admitted=False,
            actual_retained_Cal_source_joins=2 if locking else 0,
            comparison_models_required_before_Test=160 if locking else None,
            single_cold_native_reader_admitted=False,
            complete_variant_comparison_conditions=120 if selection else None,
            full_matrix_declared_conditions=640 if matrix else None,real_mass_training_admitted=False,
            native_model_calls=0,scientific_trains=0,source_unchanged=True,scientific_verdict=None)
        write(output/'result.json',result);reference=store(output/'result.json',context)
        published.mkdir();write_json_record(published/'admission.json.archive.json',reference,output_root=published)
        write(output/'terminal.json',dict(**result,reference=reference))
    finally:
        if disk:volume.release(disk['token'],note='Evaluation rule tests archived; no model calls')
        if lease:registry.release(lease['token'],note='Evaluation partition and threshold regressions closed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path)
    run(parser.parse_args().controls)
